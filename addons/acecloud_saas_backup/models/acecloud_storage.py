import logging
import re
import subprocess
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)

try:
    import boto3
    from botocore.config import Config as BotoConfig
    from botocore.exceptions import (
        BotoCoreError,
        ClientError,
        ConnectTimeoutError,
        EndpointConnectionError,
        ReadTimeoutError,
        SSLError,
    )
except ImportError:  # boto3 is declared in external_dependencies
    boto3 = None

# Changing any of these means the bucket has not been proven reachable any more.
CONNECTION_FIELDS = frozenset({
    'endpoint_url', 'region_name', 'addressing_style', 'verify_ssl',
    'access_key', 'secret_key', 'bucket_name', 'folder', 'signature_version',
})

# Regions tried when AceCloud rejects the request signature, in case the
# configured region is not the one the storage expects.
REGION_CANDIDATES = (
    'us-east-1', 'ap-south-1', 'default', 'ap-south-mum-1', 'ap-south-noi-1',
    'in-mumbai', 'in-noida', 'mumbai', 'noida',
)
SIGNATURE_ERRORS = frozenset({
    'SignatureDoesNotMatch', 'AuthorizationHeaderMalformed', 'InvalidRegion',
    'IncorrectRegion', 'InvalidSignature',
})
PERMISSION_ERRORS = frozenset({'AccessDenied', 'Forbidden', '403', ''})


def error_parts(exc):
    """(code, message, http status, response headers) of an S3 error.

    HEAD requests (HeadBucket, HeadObject) carry no error body, so their code
    is only the bare status ("403"); GET/PUT errors carry AceCloud's real
    reason, e.g. SignatureDoesNotMatch or AccessDenied."""
    if boto3 is not None and isinstance(exc, ClientError):
        meta = exc.response.get('ResponseMetadata', {}) or {}
        error = exc.response.get('Error', {}) or {}
        return (str(error.get('Code') or ''), error.get('Message') or '',
                meta.get('HTTPStatusCode'), meta.get('HTTPHeaders') or {})
    return exc.__class__.__name__, str(exc), None, {}


def clock_skew(headers):
    """Seconds this server's clock is ahead (+) or behind (-) the storage."""
    value = headers.get('date')
    if not value:
        return None
    try:
        remote = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if remote.tzinfo is None:
        remote = remote.replace(tzinfo=timezone.utc)
    return int((datetime.now(timezone.utc) - remote).total_seconds())


class AceCloudSaasStorage(models.Model):
    _name = 'acecloud.saas.storage'
    _description = 'AceCloud Storage'
    _order = 'name, id'

    name = fields.Char(required=True, default='AceCloud Storage')
    active = fields.Boolean(default=True)
    state = fields.Selection(
        [('draft', 'Draft'), ('validated', 'Validated')],
        default='draft', required=True, readonly=True, copy=False,
        help="Becomes Validated after a successful Test Connection. Backup "
             "processes can only use a validated storage.")
    endpoint_url = fields.Char(
        string='Endpoint URL', required=True,
        help="The S3 endpoint of your AceCloud region. AceCloud portal > Object "
             "Storage > Buckets > the bucket's Settings icon > S3 configuration.")
    region_name = fields.Char(
        string='Region', required=True, default='us-east-1',
        help="Region name shown in the same S3 configuration panel. If none is "
             "shown, keep us-east-1.")
    bucket_name = fields.Char(
        string='Bucket', required=True,
        help="Create the bucket first in the AceCloud portal (Object Storage > Buckets).")
    folder = fields.Char(
        string='Folder', default='saas-backups',
        help="Folder inside the bucket. Each database gets its own sub-folder.")
    access_key = fields.Char(string='Access Key', required=True, groups='base.group_system')
    secret_key = fields.Char(string='Secret Key', required=True, groups='base.group_system')
    addressing_style = fields.Selection(
        [('path', 'Path style (endpoint/bucket/file)'),
         ('virtual', 'Virtual-hosted style (bucket.endpoint/file)')],
        string='Addressing Style', default='path', required=True,
        help="Path style works with almost every S3-compatible storage. Only "
             "change it if AceCloud support asks you to.")
    verify_ssl = fields.Boolean(
        string='Verify SSL Certificate', default=True,
        help="Leave on. Turn off only for an endpoint with a self-signed certificate.")
    signature_version = fields.Selection(
        [('s3v4', 'Signature V4 (standard)'), ('s3', 'Signature V2 (legacy)')],
        string='Signature Version', default='s3v4', required=True,
        help="Keep V4. Change it only if the Connection Test Report says so.")
    connection_report = fields.Text(
        string='Connection Test Report', readonly=True, copy=False,
        help="What the last Test Connection checked, what AceCloud answered, and "
             "the most likely fix.")
    server_db = fields.Char(
        string='Set Up In Database', readonly=True, copy=False,
        default=lambda self: self.env.cr.dbname,
        help="The database this storage was set up in. If the database is "
             "copied or restored under another name, the copy disconnects "
             "itself instead of uploading into this bucket.")
    process_ids = fields.One2many('acecloud.saas.backup.process', 'storage_id',
                                  string='Backup Processes')
    process_count = fields.Integer(compute='_compute_process_count')

    # ==========================================================
    # Computes, constraints, ORM
    # ==========================================================

    def _compute_process_count(self):
        counts = dict(self.env['acecloud.saas.backup.process']._read_group(
            [('storage_id', 'in', self.ids)], ['storage_id'], ['__count']))
        for rec in self:
            rec.process_count = counts.get(rec, 0)

    @api.constrains('endpoint_url')
    def _check_endpoint_url(self):
        for rec in self:
            if not re.match(r'^https?://[^\s/]+', rec.endpoint_url or ''):
                raise ValidationError(_(
                    "The endpoint URL must start with https:// (or http://), for "
                    "example https://<endpoint shown in the AceCloud portal>."))

    @api.constrains('bucket_name')
    def _check_bucket_name(self):
        for rec in self:
            if not re.match(r'^[A-Za-z0-9][A-Za-z0-9._-]{1,61}[A-Za-z0-9]$', rec.bucket_name or ''):
                raise ValidationError(_(
                    "Bucket names are 3 to 63 characters: letters, digits, dots and "
                    "hyphens, starting and ending with a letter or digit."))

    @api.model
    def _clean_vals(self, vals):
        vals = dict(vals)
        for name in ('endpoint_url', 'region_name', 'bucket_name', 'access_key', 'secret_key'):
            if isinstance(vals.get(name), str):
                vals[name] = vals[name].strip()
        if isinstance(vals.get('endpoint_url'), str):
            vals['endpoint_url'] = vals['endpoint_url'].rstrip('/')
        if isinstance(vals.get('folder'), str):
            vals['folder'] = vals['folder'].strip().strip('/')
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [self._clean_vals(vals) for vals in vals_list]
        for vals in vals_list:
            vals['server_db'] = self.env.cr.dbname
        return super().create(vals_list)

    def write(self, vals):
        vals = self._clean_vals(vals)
        if CONNECTION_FIELDS & set(vals) and 'state' not in vals:
            vals['state'] = 'draft'
        return super().write(vals)

    # ==========================================================
    # S3 client
    # ==========================================================

    def _get_client(self, connect_timeout=10, read_timeout=120, region=None,
                    signature_version=None, attempts=3):
        """S3 client for this storage. `region` / `signature_version`
        override the saved values; the connection diagnosis uses them to try
        alternatives without saving anything."""
        self.ensure_one()
        if boto3 is None:
            raise UserError(_("The Python library boto3 is not installed on this server."))
        options = {
            'signature_version': signature_version or self.signature_version or 's3v4',
            's3': {'addressing_style': self.addressing_style},
            'connect_timeout': connect_timeout,
            'read_timeout': read_timeout,
            'retries': {'max_attempts': attempts, 'mode': 'standard'},
        }
        try:
            # botocore >= 1.36 adds CRC checksum headers to every upload. Most
            # S3-compatible stores (anything that is not AWS itself) reject or
            # mishandle them, so only send checksums where the API requires one.
            boto_config = BotoConfig(
                request_checksum_calculation='when_required',
                response_checksum_validation='when_required',
                **options)
        except TypeError:  # older botocore: the options do not exist and are not needed
            boto_config = BotoConfig(**options)
        cfg = self.sudo()  # access/secret key are restricted to base.group_system
        return boto3.session.Session().client(
            's3',
            endpoint_url=cfg.endpoint_url,
            region_name=(region if region is not None else cfg.region_name) or None,
            aws_access_key_id=cfg.access_key,
            aws_secret_access_key=cfg.secret_key,
            verify=cfg.verify_ssl,
            config=boto_config,
        )

    def _object_key(self, *parts):
        pieces = [self.folder or ''] + list(parts)
        return '/'.join(p.strip('/') for p in pieces if p and p.strip('/'))

    def _describe_error(self, exc):
        """A sentence an administrator can act on, instead of a botocore repr."""
        self.ensure_one()
        endpoint = self.endpoint_url
        bucket = self.bucket_name
        if boto3 is not None:
            if isinstance(exc, (EndpointConnectionError, ConnectTimeoutError)):
                return _(
                    "Could not reach %(endpoint)s. Check the endpoint URL, and that "
                    "this server is allowed to reach AceCloud object storage "
                    "(firewall or IP allow-list).", endpoint=endpoint)
            if isinstance(exc, SSLError):
                return _(
                    "SSL error talking to %(endpoint)s (%(error)s). Check https vs "
                    "http in the endpoint URL.", endpoint=endpoint, error=exc)
            if isinstance(exc, ReadTimeoutError):
                return _("%(endpoint)s accepted the connection but did not answer in time.",
                         endpoint=endpoint)
            if isinstance(exc, ClientError):
                error = exc.response.get('Error', {})
                code = str(error.get('Code', ''))
                status = exc.response.get('ResponseMetadata', {}).get('HTTPStatusCode')
                if code in ('NoSuchBucket', 'NotFound', '404') or status == 404:
                    return _(
                        "Bucket '%(bucket)s' was not found. Create it in the AceCloud "
                        "portal (Object Storage > Buckets) or correct the name.", bucket=bucket)
                if code in ('InvalidAccessKeyId', 'SignatureDoesNotMatch', 'AccessDenied',
                            'Forbidden', '403', 'AuthorizationHeaderMalformed') or status == 403:
                    return _(
                        "AceCloud refused the request (%(code)s). Check the access key, "
                        "secret key and region, and that this key may write to bucket "
                        "'%(bucket)s'.", code=code or status, bucket=bucket)
                return _("AceCloud returned an error: %(code)s %(message)s",
                         code=code or status, message=error.get('Message', ''))
            if isinstance(exc, BotoCoreError):
                return str(exc)
        if isinstance(exc, subprocess.CalledProcessError):
            return _("The database dump failed (pg_dump exit code %s).", exc.returncode)
        return str(exc) or exc.__class__.__name__

    # ==========================================================
    # Buttons
    # ==========================================================

    @api.model
    def _notification(self, title, message, kind, sticky=False):
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': title,
                'message': message,
                'type': kind,
                'sticky': sticky,
                'next': {'type': 'ir.actions.client', 'tag': 'soft_reload'},
            },
        }

    def action_test_connection(self):
        """Run every S3 operation a backup needs, and explain the first refusal."""
        self.ensure_one()
        ok, summary, report = self._check_connection()
        vals = {'state': 'validated' if ok else 'draft', 'connection_report': report}
        if ok:
            vals['server_db'] = self.env.cr.dbname
        self.write(vals)
        if not ok:
            _logger.info("AceCloud storage connection test failed for %s:\n%s", self.name, report)
            return self._notification(
                _("Connection failed"),
                summary + ' ' + _("Full details: Connection Test Report on this form."),
                'danger', sticky=True)
        return self._notification(_("Validated"), summary,
                                  'warning' if 'WARNING' in report else 'success')

    def action_reset_to_draft(self):
        for rec in self:
            rec.state = 'draft'
        return True

    def action_view_processes(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Backup Processes'),
            'res_model': 'acecloud.saas.backup.process',
            'view_mode': 'list,form',
            'domain': [('storage_id', '=', self.id)],
            'context': {'default_storage_id': self.id},
        }

    # ==========================================================
    # Connection test and diagnosis
    # ==========================================================

    def _check_connection(self):
        """Returns (ok, one-line summary, multi-line report)."""
        self.ensure_one()
        bucket = self.bucket_name
        probe_key = self._object_key('.acecloud-connection-test')
        folder = (self._object_key() + '/') if self.folder else ''
        lines = [
            _("Endpoint: %s", self.endpoint_url),
            _("Region: %(region)s | Signature: %(sig)s | Addressing: %(style)s",
              region=self.region_name, sig=self.signature_version, style=self.addressing_style),
            _("Bucket: %(bucket)s | Folder: %(folder)s", bucket=bucket, folder=folder or '/'),
            _("Checked at: %s UTC", fields.Datetime.to_string(fields.Datetime.now())),
            '',
        ]
        try:
            client = self._get_client(read_timeout=30, attempts=2)
        except Exception as exc:  # noqa: BLE001
            summary = self._describe_error(exc)
            return False, summary, '\n'.join(lines + [summary])

        # (operation, what it is for, needed for a backup to work at all)
        steps = [
            ('PutObject', _("upload a file"), True,
             lambda: client.put_object(Bucket=bucket, Key=probe_key,
                                       Body=b'acecloud_saas_backup connection test')),
            ('HeadObject', _("check an uploaded file's size"), True,
             lambda: client.head_object(Bucket=bucket, Key=probe_key)),
            ('ListObjectsV2', _("list the folder"), False,
             lambda: client.list_objects_v2(Bucket=bucket, Prefix=folder, MaxKeys=1)),
            ('DeleteObject', _("delete old backups, for the retention rule"), False,
             lambda: client.delete_object(Bucket=bucket, Key=probe_key)),
        ]
        warnings = []
        for operation, purpose, required, call in steps:
            try:
                call()
                lines.append('OK      %s (%s)' % (operation, purpose))
            except Exception as exc:  # noqa: BLE001 - reported to the user
                code, message, status, _headers = error_parts(exc)
                lines.append('FAILED  %s (%s): %s %s' % (operation, purpose, code or status, message))
                if required:
                    summary, diagnosis = self._diagnose(exc, operation)
                    lines += ['', _("DIAGNOSIS")] + diagnosis
                    return False, summary, '\n'.join(lines)
                warnings.append(_(
                    "%(op)s was refused, so old backups cannot be deleted automatically. "
                    "Backups still work; give this key's user list and delete rights on "
                    "the bucket, or remove old files by hand.", op=operation))
        summary = _("Bucket %s is reachable and writable.", bucket)
        if warnings:
            lines += [''] + ['WARNING ' + w for w in warnings]
            summary += ' ' + warnings[0]
        return True, summary, '\n'.join(lines)

    def _probe_list_buckets(self, region=None, signature_version=None):
        """ListBuckets is a plain GET on the endpoint: it says whether the keys
        are valid at all, independent of any bucket. Returns (names, None) or
        (None, (code, message))."""
        try:
            client = self._get_client(read_timeout=20, region=region,
                                      signature_version=signature_version, attempts=1)
            response = client.list_buckets()
            return [b['Name'] for b in response.get('Buckets', [])], None
        except Exception as exc:  # noqa: BLE001
            code, message, status, _headers = error_parts(exc)
            return None, (code or str(status or ''), message)

    def _probe_alternatives(self):
        """(region, signature version) that AceCloud accepts, if the saved ones
        are refused."""
        current = (self.region_name, self.signature_version)
        candidates = [(region, 's3v4') for region in (self.region_name,) + REGION_CANDIDATES]
        candidates.append((self.region_name, 's3'))
        seen = set()
        for region, signature in candidates:
            if (region, signature) in seen or (region, signature) == current:
                continue
            seen.add((region, signature))
            names, _error = self._probe_list_buckets(region=region, signature_version=signature)
            if names is not None:
                return region, signature, names
        return None

    def _diagnose(self, exc, operation):
        """Turn a refused request into (summary, report lines)."""
        self.ensure_one()
        if not (boto3 is not None and isinstance(exc, ClientError)):
            message = self._describe_error(exc)
            return message, [message]
        bucket = self.bucket_name
        code, message, status, headers = error_parts(exc)
        facts = [_("%(op)s answer: %(code)s %(message)s", op=operation,
                   code=code or status, message=message)]
        hints = []

        skew = clock_skew(headers)
        if skew is not None:
            facts.append(_("Clock difference between this server and AceCloud: %+d s.", skew))

        names, list_error = self._probe_list_buckets()
        list_code = list_error[0] if list_error else None
        if names is not None:
            facts.append(_("ListBuckets works, so the access key and secret key are valid. "
                           "Buckets this key can see: %s.", ', '.join(names) or _('none')))
        else:
            facts.append(_("ListBuckets answer: %(code)s %(message)s",
                           code=list_error[0], message=list_error[1]))
        codes = {code, list_code}

        if 'RequestTimeTooSkewed' in codes or (skew is not None and abs(skew) > 600):
            hints.append(_(
                "This server's clock is %(skew)+d seconds off from AceCloud's, so AceCloud "
                "rejects the signed requests. Correct the server time (enable NTP) and test again.",
                skew=skew or 0))
        elif 'InvalidAccessKeyId' in codes:
            hints.append(_(
                "AceCloud does not recognise the access key. Check that the Access Key field "
                "holds the access key (the value starting with AKIA) and the Secret Key field "
                "the 40-character secret, not swapped, and that the endpoint URL belongs to the "
                "region where this key was created."))
        elif code == 'NoSuchBucket' or (names is not None and bucket not in names):
            hints.append(_(
                "Bucket '%(bucket)s' is not one of the buckets this key can see (%(names)s). "
                "Check the spelling, or in the AceCloud portal open the bucket > Settings > "
                "Access Control and give this key's S3 user access to it.",
                bucket=bucket, names=', '.join(names or []) or _('none')))
        elif code in ('PermanentRedirect', 'TemporaryRedirect') or status in (301, 307):
            endpoint = exc.response.get('Error', {}).get('Endpoint')
            hints.append(_(
                "The bucket lives on another endpoint%(where)s. Use that endpoint URL.",
                where=(" (%s)" % endpoint) if endpoint else ''))
        elif codes & SIGNATURE_ERRORS or (names is None and list_code in PERMISSION_ERRORS - {'AccessDenied'}):
            expected = re.search(r"expecting '([^']+)'", message or '') or \
                re.search(r"expecting '([^']+)'", (list_error or ('', ''))[1] or '')
            alternative = self._probe_alternatives()
            if expected:
                hints.append(_("AceCloud expects region '%s'. Set Region to it and test again.",
                               expected.group(1)))
            elif alternative:
                region, signature, alt_names = alternative
                hints.append(_(
                    "AceCloud accepts these keys with Region '%(region)s' and Signature "
                    "%(sig)s (buckets visible: %(names)s). Set those two fields and test again.",
                    region=region, sig='V4' if signature == 's3v4' else 'V2',
                    names=', '.join(alt_names) or _('none')))
            else:
                hints.append(_(
                    "AceCloud rejects the request signature with every region tried. The "
                    "secret key most likely does not belong to this access key: copy both "
                    "again from the AceCloud messages (the secret is 40 characters) and "
                    "check they are not swapped."))
        elif names is not None or list_code == 'AccessDenied':
            hints.append(_(
                "The keys are valid, but this key's user is not allowed to %(what)s in bucket "
                "'%(bucket)s'. In the AceCloud portal open the bucket > Settings > Access "
                "Control and give this key's S3 user read and write access.",
                what=_('upload files') if operation == 'PutObject' else _('read files'),
                bucket=bucket))
        else:
            hints.append(self._describe_error(exc))

        return hints[0], hints + [''] + facts

    # ==========================================================
    # Copied / restored database guard
    # ==========================================================

    @api.model
    def _disconnect_if_copied(self):
        """Storages set up in another database (this one is a copy or a
        restore under a new name) go back to Draft, and the processes using
        them are cancelled, so the copy never uploads into or prunes the
        original's bucket. Returns the storages that were disconnected."""
        dbname = self.env.cr.dbname
        moved = self.sudo().with_context(active_test=False).search([('server_db', '!=', dbname)])
        if not moved:
            return moved
        for storage in moved:
            message = _(
                "This storage was set up in database '%(original)s' but this database is "
                "'%(current)s' (it was copied or restored). It was set back to Draft and its "
                "backup processes were cancelled, so this copy cannot write into the "
                "original's bucket. Check the bucket and folder, press Test Connection, "
                "then reset and confirm the processes you want here.",
                original=storage.server_db, current=dbname)
            _logger.warning(message)
            processes = storage.process_ids.filtered(lambda p: p.state != 'cancel')
            processes.write({'state': 'cancel', 'run_requested': False})
            for process in processes:
                process.message_post(body=message)
            storage.write({'state': 'draft', 'server_db': dbname, 'connection_report': message})
        return moved
