import hashlib
import io
import json
import os
import re
import tempfile
import zipfile
from datetime import timedelta
from unittest.mock import MagicMock, patch

import requests
from botocore.exceptions import ClientError, EndpointConnectionError
from requests.structures import CaseInsensitiveDict

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, TransactionCase, tagged
from odoo.tools import config as odoo_config
from odoo.tools import mute_logger

PKG = 'odoo.addons.acecloud_saas_backup.models'
STORAGE = PKG + '.acecloud_storage.AceCloudSaasStorage'
PROCESS = PKG + '.backup_process.AceCloudSaasBackupProcess'
REQUESTS = PKG + '.backup_process.requests'
LOGGERS = (PKG + '.backup_process', PKG + '.acecloud_storage')


def client_error(code, status, operation='PutObject'):
    return ClientError(
        {'Error': {'Code': code, 'Message': code},
         'ResponseMetadata': {'HTTPStatusCode': status, 'HTTPHeaders': {}}},
        operation)


def make_zip(dbname, files=2, dump=True, manifest_db=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as archive:
        if dump:
            archive.writestr('dump.sql', 'CREATE TABLE res_partner ();\n')
        archive.writestr('manifest.json', json.dumps(
            {'odoo_dump': '1', 'db_name': manifest_db or dbname, 'version': '18.0'}))
        for i in range(files):
            archive.writestr('filestore/ab/file%d' % i, 'attachment %d' % i)
    return buf.getvalue()


class FakeResponse:
    """Enough of requests.Response for the backup page."""

    def __init__(self, status=200, body=b'', headers=None):
        self.status_code = status
        self.headers = CaseInsensitiveDict(headers or {})
        self._body = body

    def iter_content(self, chunk_size=1):
        for i in range(0, len(self._body), 1000):
            yield self._body[i:i + 1000]

    @property
    def text(self):
        return self._body.decode(errors='replace')

    def json(self):
        return json.loads(self._body)

    def close(self):
        pass


def backup_response(payload, filename='x.zip', length=None):
    headers = {'Content-Disposition': 'attachment; filename=%s' % filename,
               'Content-Type': 'application/octet-stream'}
    if length is not None:
        headers['Content-Length'] = str(length)
    return FakeResponse(200, payload, headers)


@tagged('post_install', '-at_install')
class TestAceCloudSaasBackup(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Storage = cls.env['acecloud.saas.storage']
        cls.Process = cls.env['acecloud.saas.backup.process']
        cls.Detail = cls.env['acecloud.saas.backup.detail']
        cls.dbname = cls.env.cr.dbname
        cls.storage = cls.Storage.create({
            'name': 'Test storage',
            'endpoint_url': ' https://s3.example.test/ ',
            'region_name': 'us-east-1',
            'bucket_name': 'qwik-backup',
            'folder': '/saas-backups/',
            'access_key': ' AKIATEST ',
            'secret_key': 'secret',
        })
        cls.storage.write({'state': 'validated'})
        cls.process = cls.Process.create({
            'source': 'client',
            'db_name': 'aveliquor.qwiktech.io',
            'client_url': ' https://aveliquor.qwiktech.io/ ',
            'master_password': 'tenant-master',
            'storage_id': cls.storage.id,
            'frequency_cycle': 'daily',
            'notify_on': 'never',
            'retention': 3,
        })

    # ------------------------------------------------------------- helpers

    def _s3(self, remote_size=None):
        client = MagicMock()
        if remote_size is not None:
            client.head_object.return_value = {'ContentLength': remote_size}
        client.generate_presigned_url.return_value = 'https://s3.example.test/signed'
        return client

    def _run_client_backup(self, response, client=None, process=None):
        """Run a backup of `process` whose backup page answers `response`."""
        process = process or self.process
        client = client or self._s3()
        if not client.head_object.return_value or isinstance(client.head_object.return_value, MagicMock):
            client.head_object.side_effect = lambda **kw: {'ContentLength': self._uploaded_size(client)}
        with patch(STORAGE + '._get_client', return_value=client), \
                patch(REQUESTS + '.post', return_value=response) as post, \
                mute_logger(*LOGGERS):
            detail = process._run_backup(trigger='manual')
        return detail, client, post

    @staticmethod
    def _uploaded_size(client):
        path = client.upload_file.call_args.args[0]
        return os.path.getsize(path)

    def _detail(self, process, days_old, status='success', key=None):
        return self.Detail.create({
            'process_id': process.id,
            'storage_id': process.storage_id.id,
            'bucket_name': 'qwik-backup',
            'db_name': process.db_name,
            'status': status,
            'object_key': key or 'saas-backups/%s/old-%s.zip' % (process.db_name, days_old),
            'backup_date_time': fields.Datetime.now() - timedelta(days=days_old),
        })

    # ------------------------------------------------------------- storage

    def test_storage_create_cleans_values_and_pins_database(self):
        self.assertEqual(self.storage.endpoint_url, 'https://s3.example.test')
        self.assertEqual(self.storage.folder, 'saas-backups')
        self.assertEqual(self.storage.sudo().access_key, 'AKIATEST')
        self.assertEqual(self.storage.server_db, self.dbname)

    def test_storage_connection_field_change_returns_to_draft(self):
        self.storage.write({'name': 'Renamed'})
        self.assertEqual(self.storage.state, 'validated')
        self.storage.write({'bucket_name': 'another-bucket'})
        self.assertEqual(self.storage.state, 'draft')

    def test_storage_constraints(self):
        with self.assertRaises(ValidationError):
            self.storage.write({'endpoint_url': 's3.example.test'})
        with self.assertRaises(ValidationError):
            self.storage.write({'bucket_name': 'a'})

    def test_real_client_is_configured_for_s3_compatible_storage(self):
        client = self.storage._get_client()
        self.assertEqual(client.meta.endpoint_url, 'https://s3.example.test')
        self.assertEqual(client.meta.config.s3['addressing_style'], 'path')
        if hasattr(client.meta.config, 'request_checksum_calculation'):
            self.assertEqual(client.meta.config.request_checksum_calculation, 'when_required')

    def _validate(self, factory):
        self.storage.write({'state': 'draft'})
        with patch(STORAGE + '._get_client', autospec=True,
                   side_effect=lambda record, **kwargs: factory(**kwargs)), mute_logger(*LOGGERS):
            return self.storage.action_test_connection()

    def test_validate_success(self):
        client = MagicMock()
        action = self._validate(lambda **kw: client)
        self.assertEqual(self.storage.state, 'validated')
        self.assertEqual(action['params']['type'], 'success')
        self.assertEqual(client.put_object.call_args.kwargs['Key'],
                         'saas-backups/.acecloud-connection-test')
        self.assertEqual(client.list_objects_v2.call_args.kwargs['Prefix'], 'saas-backups/')
        client.delete_object.assert_called_once()
        self.assertNotIn('FAILED', self.storage.connection_report)

    def test_validate_without_list_or_delete_rights_warns(self):
        client = MagicMock()
        client.list_objects_v2.side_effect = client_error('AccessDenied', 403, 'ListObjectsV2')
        client.delete_object.side_effect = client_error('AccessDenied', 403, 'DeleteObject')
        action = self._validate(lambda **kw: client)
        self.assertEqual(self.storage.state, 'validated')
        self.assertEqual(action['params']['type'], 'warning')

    def test_validate_diagnoses_refusals(self):
        cases = [
            (lambda **kw: self._refusing(EndpointConnectionError(endpoint_url='https://x')),
             'Could not reach'),
            (lambda **kw: self._refusing(client_error('AccessDenied', 403), buckets=['qwik-backup']),
             'not allowed to upload files'),
            (lambda **kw: self._refusing(client_error('AccessDenied', 403), buckets=['other']),
             'is not one of the buckets this key can see'),
            (self._region_factory, "Region 'ap-south-mum-1'"),
        ]
        for factory, expected in cases:
            action = self._validate(factory)
            self.assertEqual(self.storage.state, 'draft')
            self.assertEqual(action['params']['type'], 'danger')
            self.assertIn(expected, self.storage.connection_report)

    def _refusing(self, error, buckets=None, list_error=None):
        client = MagicMock()
        client.put_object.side_effect = error
        if list_error:
            client.list_buckets.side_effect = list_error
        else:
            client.list_buckets.return_value = {'Buckets': [{'Name': n} for n in buckets or []]}
        return client

    def _region_factory(self, region=None, **kw):
        error = client_error('SignatureDoesNotMatch', 403)
        if region == 'ap-south-mum-1':
            return self._refusing(error, buckets=['qwik-backup'])
        return self._refusing(error, list_error=error)

    # ------------------------------------------------------- process setup

    def test_process_gets_a_number_and_clean_values(self):
        self.assertRegex(self.process.name, r'^ACB\d{4}$')
        self.assertEqual(self.process.client_url, 'https://aveliquor.qwiktech.io')
        self.assertEqual(self.process.state, 'draft')

    def test_client_url_is_suggested_from_the_database_name(self):
        form = Form(self.Process)
        form.notify_on = 'never'
        form.db_name = 'david.qwiktech.io'
        self.assertEqual(form.client_url, 'https://david.qwiktech.io')
        process = form.save()
        self.assertEqual(process.storage_id, self.storage)

    def test_process_constraints(self):
        with self.assertRaises(ValidationError):
            self.process.write({'db_name': 'bad name; drop'})
        with self.assertRaises(ValidationError):
            self.process.write({'client_url': 'aveliquor.qwiktech.io'})
        with self.assertRaises(ValidationError):
            self.process.write({'enable_retention': True, 'retention': 0})
        with self.assertRaises(ValidationError):
            self.process.write({'notify_on': 'failure', 'notify_emails': 'not-an-address'})
        with self.assertRaises(ValidationError):
            self.process.write({'notify_on': 'failure', 'notify_emails': False})

    def test_confirm_checks_storage_and_client(self):
        self.storage.write({'state': 'draft'})
        with self.assertRaises(UserError):
            self.process.action_confirm()
        self.storage.write({'state': 'validated'})
        self.process.sudo().master_password = False
        with patch.dict(odoo_config.options, {'master_passwd': False}), self.assertRaises(UserError):
            self.process.action_confirm()
        self.process.sudo().master_password = 'tenant-master'
        self.process.action_confirm()
        self.assertEqual(self.process.state, 'confirm')
        self.assertEqual(self.process.next_run, self.process.backup_starting_time)

    def test_state_flow_and_deletion_rules(self):
        self.process.action_confirm()
        self.process.write({'state': 'running'})
        with self.assertRaises(UserError):
            self.process.unlink()
        self.process.action_cancel()
        self.assertEqual(self.process.state, 'cancel')
        kept = self._detail(self.process, 1)
        with self.assertRaises(UserError):
            self.process.unlink()
        kept.write({'status': 'dropped'})
        self.process.action_draft()
        self.assertEqual(self.process.state, 'draft')
        self.assertFalse(self.process.next_run)
        self.process.unlink()

    def test_schedule_change_moves_the_next_backup(self):
        now = fields.Datetime.now()
        self.process.write({'backup_starting_time': now - timedelta(days=10, hours=1)})
        self.process.action_confirm()
        self.process.write({'state': 'running'})
        self.process.write({'frequency_cycle': 'half_day'})
        self.assertGreater(self.process.next_run, now)
        self.assertLessEqual(self.process.next_run, now + timedelta(hours=12))
        self.process.write({'frequency_cycle': 'weekly'})
        self.assertLessEqual(self.process.next_run, now + timedelta(weeks=1))
        # Anchored on the starting time: always a whole number of weeks after it.
        self.assertEqual((self.process.next_run - self.process.backup_starting_time).days % 7, 0)

    def test_backup_now_queues_the_scheduled_action(self):
        cron_class = type(self.env['ir.cron'])
        with patch.object(cron_class, '_trigger', autospec=True) as trigger:
            action = self.process.action_backup_now()
        self.assertTrue(self.process.run_requested)
        trigger.assert_called_once()
        self.assertEqual(action['params']['type'], 'info')
        self.process.action_cancel()
        with self.assertRaises(UserError):
            self.process.action_backup_now()

    # ------------------------------------------------------- client backup

    def test_client_backup_downloads_verifies_and_uploads(self):
        payload = make_zip('aveliquor.qwiktech.io', files=2)
        detail, client, post = self._run_client_backup(backup_response(payload, length=len(payload)))

        self.assertEqual(detail.status, 'success', detail.message)
        url = post.call_args.args[0]
        self.assertEqual(url, 'https://aveliquor.qwiktech.io/saas/database/backup')
        self.assertEqual(post.call_args.kwargs['data'], {
            'master_pwd': 'tenant-master', 'name': 'aveliquor.qwiktech.io', 'backup_format': 'zip'})
        self.assertFalse(post.call_args.kwargs['allow_redirects'])
        path, bucket, key = client.upload_file.call_args.args
        self.assertEqual(bucket, 'qwik-backup')
        self.assertRegex(key, r'^saas-backups/aveliquor\.qwiktech\.io/aveliquor\.qwiktech\.io_'
                              r'\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d\.zip$')
        self.assertEqual(detail.object_key, key)
        self.assertEqual(detail.file_size, len(payload))
        self.assertEqual(detail.sha256, hashlib.sha256(payload).hexdigest())
        self.assertEqual(client.upload_file.call_args.kwargs['ExtraArgs']['Metadata']['sha256'], detail.sha256)
        self.assertIn('2 attachment files', detail.message)
        self.assertFalse(os.path.exists(path), "the temporary file must be removed")
        self.assertEqual(self.process.last_backup_state, 'success')
        self.assertEqual(self.process.last_success_date, detail.date_end)

    def test_master_password_falls_back_to_the_server_configuration(self):
        self.process.sudo().master_password = False
        payload = make_zip('aveliquor.qwiktech.io')
        with patch.dict(odoo_config.options, {'master_passwd': 'kit-master'}):
            detail, _client, post = self._run_client_backup(backup_response(payload))
        self.assertEqual(detail.status, 'success', detail.message)
        self.assertEqual(post.call_args.kwargs['data']['master_pwd'], 'kit-master')

    def test_client_refusals_are_explained(self):
        cases = [
            (FakeResponse(200, b'Database backup error: Access Denied', {'Content-Type': 'text/html'}),
             'refused the master password'),
            (FakeResponse(200, b'Database backup error: database "x" does not exist'),
             'could not make the backup: Database backup error: database "x" does not exist'),
            (FakeResponse(404, b'<html>Not Found</html>'), 'wk_saas_tool'),
            (FakeResponse(301, b'', {'Location': 'https://www.aveliquor.qwiktech.io/'}),
             'redirects to https://www.aveliquor.qwiktech.io/'),
            (FakeResponse(502, b'<h1>Bad Gateway</h1>'), 'HTTP 502: Bad Gateway'),
        ]
        for response, expected in cases:
            detail, client, _post = self._run_client_backup(response)
            self.assertEqual(detail.status, 'failure')
            self.assertIn(expected, detail.message)
            client.upload_file.assert_not_called()
        self.assertEqual(self.process.last_backup_state, 'failure')

    def test_broken_or_wrong_files_are_refused(self):
        good = make_zip('aveliquor.qwiktech.io')
        cases = [
            (backup_response(good, length=len(good) + 10), 'stopped early'),
            (backup_response(good[:len(good) // 2]), 'incomplete or damaged'),
            (backup_response(make_zip('aveliquor.qwiktech.io', dump=False)), 'no dump.sql'),
            (backup_response(make_zip('x', manifest_db='david.qwiktech.io')), "of database 'david.qwiktech.io'"),
            (backup_response(b''), 'empty backup'),
        ]
        for response, expected in cases:
            detail, client, _post = self._run_client_backup(response)
            self.assertEqual(detail.status, 'failure', expected)
            self.assertIn(expected, detail.message)
            client.upload_file.assert_not_called()

    def test_client_connection_errors(self):
        client = self._s3()
        with patch(STORAGE + '._get_client', return_value=client), \
                patch(REQUESTS + '.post', side_effect=requests.exceptions.ConnectionError('refused')), \
                mute_logger(*LOGGERS):
            detail = self.process._run_backup()
        self.assertEqual(detail.status, 'failure')
        self.assertIn('Could not reach https://aveliquor.qwiktech.io', detail.message)

    def test_dump_format_from_a_client(self):
        self.process.backup_format = 'dump'
        detail, client, post = self._run_client_backup(backup_response(b'PGDMP' + os.urandom(100)))
        self.assertEqual(detail.status, 'success', detail.message)
        self.assertEqual(post.call_args.kwargs['data']['backup_format'], 'dump')
        self.assertTrue(detail.object_key.endswith('.dump'))
        detail, _client, _post = self._run_client_backup(backup_response(b'<html>oops</html>'))
        self.assertEqual(detail.status, 'failure')
        self.assertIn('not a pg_dump', detail.message)

    def test_unvalidated_storage_fails_without_contacting_anyone(self):
        self.storage.write({'state': 'draft'})
        detail, client, post = self._run_client_backup(backup_response(make_zip('x')))
        self.assertEqual(detail.status, 'failure')
        self.assertIn('is not validated', detail.message)
        post.assert_not_called()
        client.upload_file.assert_not_called()

    def test_size_mismatch_is_a_failure(self):
        client = self._s3(remote_size=1)
        detail, _client, _post = self._run_client_backup(
            backup_response(make_zip('aveliquor.qwiktech.io')), client=client)
        self.assertEqual(detail.status, 'failure')
        self.assertIn('Upload check failed', detail.message)
        self.assertFalse(self.process.last_success_date)

    # ------------------------------------------------------- notifications

    def test_failures_are_emailed_and_successes_only_when_asked(self):
        self.process.write({'notify_on': 'failure', 'notify_emails': 'it@example.com'})
        template_class = type(self.env['mail.template'])
        with patch.object(template_class, 'send_mail', autospec=True) as send_mail:
            detail, _c, _p = self._run_client_backup(FakeResponse(200, b'Database backup error: boom'))
            self.assertEqual(detail.status, 'failure')
            send_mail.assert_called_once()
            self.assertEqual(send_mail.call_args.args[1], detail.id)
            send_mail.reset_mock()
            detail, _c, _p = self._run_client_backup(backup_response(make_zip('aveliquor.qwiktech.io')))
            self.assertEqual(detail.status, 'success')
            send_mail.assert_not_called()
            self.process.notify_on = 'always'
            self._run_client_backup(backup_response(make_zip('aveliquor.qwiktech.io')))
            send_mail.assert_called_once()

    def test_notification_template_renders(self):
        self.process.write({'notify_on': 'failure', 'notify_emails': 'a@example.com, b@example.com'})
        detail = self._detail(self.process, 0, status='failure')
        detail.message = 'Something specific went wrong'
        template = self.env.ref('acecloud_saas_backup.mail_template_backup_result')
        values = template._generate_template(
            detail.ids, ('subject', 'body_html', 'email_to'))[detail.id]
        self.assertIn('FAILED', values['subject'])
        self.assertIn('aveliquor.qwiktech.io', values['subject'])
        self.assertIn(self.process.name, values['subject'])
        self.assertIn('Something specific went wrong', str(values['body_html']))
        mail = self.env['mail.mail'].browse(template.send_mail(detail.id, force_send=False))
        self.assertEqual(mail.email_to, 'a@example.com, b@example.com')

    # ---------------------------------------------------------- test client

    def test_test_client(self):
        version = FakeResponse(200, json.dumps({'result': {'server_version': '18.0'}}).encode())
        with patch(REQUESTS + '.post', return_value=version), \
                patch(REQUESTS + '.get', return_value=FakeResponse(405)):
            action = self.process.action_test_client()
        self.assertEqual(action['params']['type'], 'success')
        self.assertIn('18.0', action['params']['message'])
        with patch(REQUESTS + '.post', return_value=version), \
                patch(REQUESTS + '.get', return_value=FakeResponse(404)):
            action = self.process.action_test_client()
        self.assertEqual(action['params']['type'], 'danger')
        self.assertIn('wk_saas_tool', action['params']['message'])
        # A site that is not Odoo: requests' JSON error is also a RequestException,
        # so it must not be reported as "could not reach".
        with patch(REQUESTS + '.post', return_value=FakeResponse(200, b'<html>hello</html>')), \
                patch(REQUESTS + '.get', return_value=FakeResponse(404)):
            action = self.process.action_test_client()
        self.assertIn('not like an Odoo server', action['params']['message'])
        self.assertNotIn('Could not reach', action['params']['message'])
        with patch(REQUESTS + '.post', side_effect=requests.exceptions.ConnectTimeout('timeout')):
            action = self.process.action_test_client()
        self.assertIn('Could not reach', action['params']['message'])
        with patch(REQUESTS + '.post', return_value=FakeResponse(301, b'', {'Location': 'https://x.test/'})):
            action = self.process.action_test_client()
        self.assertIn('redirects to https://x.test/', action['params']['message'])

    # --------------------------------------------------- this server's DB

    def test_local_backup_with_database_manager_disabled(self):
        """Production sets list_db = False, which makes Odoo's dump_db refuse
        to run. Both formats must still produce a valid file."""
        local = self.Process.create({
            'source': 'local', 'db_name': self.dbname, 'storage_id': self.storage.id,
            'notify_on': 'never',
        })
        old_list_db = odoo_config['list_db']
        odoo_config['list_db'] = False
        uploaded = {}

        def keep_copy(path, bucket, key, **kwargs):
            with open(path, 'rb') as fh:
                uploaded['data'] = fh.read()

        try:
            with tempfile.TemporaryDirectory() as tmp:
                filestore = os.path.join(tmp, 'filestore')
                os.makedirs(os.path.join(filestore, 'ab'))
                with open(os.path.join(filestore, 'ab', 'abcdef'), 'wb') as fh:
                    fh.write(b'plain text attachment ' * 50)
                with open(os.path.join(filestore, 'ab', 'photo'), 'wb') as fh:
                    fh.write(b'\xff\xd8\xff\xe0' + os.urandom(2000))
                client = self._s3()
                client.upload_file.side_effect = keep_copy
                client.head_object.side_effect = lambda **kw: {'ContentLength': len(uploaded['data'])}
                with patch.object(odoo_config, 'filestore', lambda dbname: filestore), \
                        patch(STORAGE + '._get_client', return_value=client), mute_logger(*LOGGERS):
                    detail = local._run_backup()
                self.assertEqual(detail.status, 'success', detail.message)
                self.assertIn('2 attachment files', detail.message)
                with zipfile.ZipFile(io.BytesIO(uploaded['data'])) as archive:
                    self.assertIsNone(archive.testzip())
                    self.assertIn('CREATE TABLE', archive.read('dump.sql').decode()[:200000])
                    manifest = json.loads(archive.read('manifest.json'))
                    self.assertEqual(manifest['db_name'], self.dbname)
                    self.assertIn('acecloud_saas_backup', manifest['modules'])
                    self.assertEqual(archive.getinfo('filestore/ab/abcdef').compress_type, zipfile.ZIP_DEFLATED)
                    self.assertEqual(archive.getinfo('filestore/ab/photo').compress_type, zipfile.ZIP_STORED)

                # No file store on this server: still a backup, and it says so.
                with patch.object(odoo_config, 'filestore', lambda dbname: os.path.join(tmp, 'none')), \
                        patch(STORAGE + '._get_client', return_value=client), mute_logger(*LOGGERS):
                    detail = local._run_backup()
                self.assertEqual(detail.status, 'success', detail.message)
                self.assertIn('no attachment files', detail.message)

                local.backup_format = 'dump'
                with patch(STORAGE + '._get_client', return_value=client), mute_logger(*LOGGERS):
                    detail = local._run_backup()
                self.assertEqual(detail.status, 'success', detail.message)
                self.assertEqual(uploaded['data'][:5], b'PGDMP')
        finally:
            odoo_config['list_db'] = old_list_db

    # ----------------------------------------------- retention, download

    def test_retention_keeps_the_newest_of_this_process_only(self):
        other = self.process.copy({'db_name': 'david.qwiktech.io', 'client_url': 'https://david.qwiktech.io'})
        ours = [self._detail(self.process, days) for days in (1, 2, 3, 4, 5)]
        failed = self._detail(self.process, 6, status='failure')
        theirs = [self._detail(other, days) for days in (7, 8, 9, 10)]
        client = self._s3()
        with patch(STORAGE + '._get_client', return_value=client):
            dropped = self.process._apply_retention()
        self.assertEqual(set(dropped.ids), {ours[3].id, ours[4].id})
        self.assertEqual(dropped.mapped('status'), ['dropped', 'dropped'])
        self.assertEqual(sorted(c.kwargs['Key'] for c in client.delete_object.call_args_list),
                         sorted([ours[3].object_key, ours[4].object_key]))
        self.assertEqual(set(d.status for d in ours[:3]), {'success'})
        self.assertEqual(failed.status, 'failure')
        self.assertEqual(set(d.status for d in theirs), {'success'})
        self.process.enable_retention = False
        with patch(STORAGE + '._get_client', return_value=client):
            self.assertFalse(self.process._apply_retention())

    def test_backup_runs_retention(self):
        for days in (1, 2, 3):
            self._detail(self.process, days)
        detail, client, _post = self._run_client_backup(backup_response(make_zip('aveliquor.qwiktech.io')))
        self.assertEqual(detail.status, 'success')
        self.assertIn('Removed 1 old backup(s)', detail.message)
        self.assertEqual(client.delete_object.call_count, 1)

    def test_download_delete_and_unlink(self):
        detail = self._detail(self.process, 1)
        client = self._s3()
        with patch(STORAGE + '._get_client', return_value=client):
            action = detail.action_download()
            self.assertEqual(action['url'], 'https://s3.example.test/signed')
            with self.assertRaises(UserError):
                detail.unlink()
            detail.action_delete_file()
        self.assertEqual(detail.status, 'dropped')
        client.delete_object.assert_called_once_with(Bucket='qwik-backup', Key=detail.object_key)
        with self.assertRaises(UserError):
            detail.action_download()
        detail.unlink()

    # ------------------------------------------------------------ scheduler

    def test_cron_runs_one_due_process_then_queues_itself_again(self):
        now = fields.Datetime.now()
        start = now - timedelta(days=3, hours=2)
        due = self.process
        due.write({'backup_starting_time': start})
        due.action_confirm()
        due_too = due.copy({'db_name': 'david.qwiktech.io', 'client_url': 'https://david.qwiktech.io', 'master_password': 'tenant-master'})
        due_too.write({'backup_starting_time': start})
        due_too.action_confirm()
        later = due.copy({'db_name': 'vuf.qwiktech.io', 'client_url': 'https://vuf.qwiktech.io', 'master_password': 'tenant-master'})
        later.write({'backup_starting_time': now + timedelta(hours=5)})
        later.action_confirm()
        draft = due.copy({'db_name': 'draft.qwiktech.io', 'client_url': 'https://draft.qwiktech.io', 'master_password': 'tenant-master'})
        draft.write({'backup_starting_time': start})
        requested = due.copy({'db_name': 'req.qwiktech.io', 'client_url': 'https://req.qwiktech.io', 'master_password': 'tenant-master'})
        requested.write({'run_requested': True})
        cancelled = due.copy({'db_name': 'old.qwiktech.io', 'client_url': 'https://old.qwiktech.io', 'master_password': 'tenant-master'})
        cancelled.write({'state': 'cancel', 'run_requested': True})

        ran = []
        cron_class = type(self.env['ir.cron'])

        def run_cron():
            with patch(PROCESS + '._run_backup', autospec=True,
                       side_effect=lambda rec, trigger='manual', commit=False: ran.append((rec.id, trigger))), \
                    patch.object(cron_class, '_trigger', autospec=True) as trigger:
                self.Process._cron_run_backups(commit=False)
            return trigger.called

        ours = {due.id, due_too.id, later.id, draft.id, requested.id, cancelled.id}
        requeued = []
        for _i in range(5):
            requeued.append(run_cron())
        ran = [r for r in ran if r[0] in ours]
        # The requested one first, then the two due ones, one per run.
        self.assertEqual(ran, [(requested.id, 'manual'), (due.id, 'scheduled'), (due_too.id, 'scheduled')])
        self.assertEqual(requeued[:3], [True, True, False])
        self.assertFalse(requested.run_requested)
        self.assertEqual(requested.state, 'draft')
        for process in (due, due_too):
            self.assertEqual(process.state, 'running')
            self.assertGreater(process.next_run, now)
            self.assertLessEqual(process.next_run, now + timedelta(days=1))
            self.assertEqual(process.next_run.minute, start.minute)
        self.assertEqual(later.state, 'confirm')
        self.assertEqual(draft.state, 'draft')
        self.assertTrue(cancelled.run_requested)

    def test_cron_closes_interrupted_runs(self):
        detail = self._detail(self.process, 0, status='running')
        self.Process._cron_run_backups(commit=False)
        self.assertEqual(detail.status, 'failure')
        self.assertIn('Interrupted', detail.message)
        self.assertEqual(self.process.last_backup_state, 'failure')

    def test_copied_database_cancels_instead_of_uploading(self):
        self.process.action_confirm()
        self.process.write({'run_requested': True})
        self.env.cr.execute("UPDATE acecloud_saas_storage SET server_db = 'production_db' WHERE id = %s",
                            [self.storage.id])
        self.storage.invalidate_recordset(['server_db'])
        with patch(PROCESS + '._run_backup', autospec=True) as run, mute_logger(*LOGGERS):
            self.Process._cron_run_backups(commit=False)
        run.assert_not_called()
        self.assertEqual(self.storage.state, 'draft')
        self.assertEqual(self.storage.server_db, self.dbname)
        self.assertIn('production_db', self.storage.connection_report)
        self.assertEqual(self.process.state, 'cancel')
        self.assertFalse(self.process.run_requested)
        self.assertTrue(any('production_db' in (m.body or '') for m in self.process.message_ids))

    def test_overdue_warning(self):
        self.process.write({'state': 'running', 'frequency_cycle': 'daily'})
        self.process.sudo().write({'last_success_date': fields.Datetime.now() - timedelta(days=3)})
        self.assertTrue(self.process.is_overdue)
        self.process.sudo().write({'last_success_date': fields.Datetime.now() - timedelta(hours=20)})
        self.assertFalse(self.process.is_overdue)

    def test_views_load(self):
        for model in (self.Storage, self.Process, self.Detail):
            for view_type in ('list', 'form', 'search'):
                arch = model.get_view(view_type=view_type)['arch']
                self.assertTrue(arch)
        self.assertTrue(re.search(r'name="action_confirm"', self.Process.get_view(view_type='form')['arch']))
