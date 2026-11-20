import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import time
import zipfile
from contextlib import closing
from datetime import datetime, timedelta
from datetime import time as dt_time

import pytz
import requests
from dateutil.relativedelta import relativedelta

import odoo
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import config as odoo_config
from odoo.tools.mail import single_email_re
from odoo.tools.misc import exec_pg_environ, find_pg_tool

_logger = logging.getLogger(__name__)

try:
    from boto3.s3.transfer import TransferConfig
except ImportError:  # boto3 is declared in external_dependencies
    TransferConfig = None

MB = 1024 * 1024
TIMESTAMP_FORMAT = '%Y-%m-%d_%H-%M-%S'
DB_NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]+$')
CLIENT_URL_RE = re.compile(r'^https?://[^\s/]+(/[^\s]*)?$')
BACKUP_PAGE = '/saas/database/backup'
# A client builds the whole zip before it sends the first byte, so the wait
# for an answer has to cover that.
CLIENT_CONNECT_TIMEOUT = 20
CLIENT_READ_TIMEOUT = 1800
REDIRECT_CODES = (301, 302, 303, 307, 308)

CYCLES = [
    ('half_day', 'Twice a day'),
    ('daily', 'Daily'),
    ('weekly', 'Weekly'),
    ('monthly', 'Monthly'),
    ('yearly', 'Yearly'),
]
CYCLE_STEPS = {
    'half_day': relativedelta(hours=12),
    'daily': relativedelta(days=1),
    'weekly': relativedelta(weeks=1),
    'monthly': relativedelta(months=1),
    'yearly': relativedelta(years=1),
}

# File signatures of formats that are compressed already.
INCOMPRESSIBLE_MAGIC = (
    b'\xff\xd8\xff',        # JPEG
    b'\x89PNG',             # PNG
    b'GIF8',                # GIF
    b'RIFF',                # WebP, WAV, AVI
    b'%PDF',                # PDF
    b'PK\x03\x04',          # zip, docx, xlsx, odt
    b'\x1f\x8b',            # gzip
    b'BZh',                 # bzip2
    b'\xfd7zXZ',            # xz
    b"7z\xbc\xaf'\x1c",     # 7-zip
    b'Rar!',                # rar
    b'\x1aE\xdf\xa3',       # webm, mkv
)


def next_slot(start, step, now):
    """First moment start + k * step (k >= 0) that is later than `now`."""
    run = start
    while run <= now:
        run += step
    return run


class AceCloudSaasBackupProcess(models.Model):
    _name = 'acecloud.saas.backup.process'
    _description = 'AceCloud Backup Process'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='Process Name', default='New', readonly=True, copy=False)
    state = fields.Selection(
        [('draft', 'Draft'), ('confirm', 'Confirmed'), ('running', 'Running'),
         ('cancel', 'Cancelled')],
        default='draft', required=True, readonly=True, copy=False, tracking=True,
        help="Draft: being set up. Confirmed: waits for the starting time. "
             "Running: backups run on the schedule. Cancelled: stopped.")
    company_id = fields.Many2one(
        'res.company', string='Company', required=True,
        default=lambda self: self.env.company,
        help="Its e-mail address is the sender of the backup notifications.")

    # ==== What ====
    source = fields.Selection(
        [('client', 'SaaS client (through its backup page)'),
         ('local', 'Database on this server')],
        string='Source', default='client', required=True, tracking=True,
        help="SaaS client: the client builds the backup itself through its "
             "/saas/database/backup page (SaaS Tool module) and this server "
             "downloads it, so a zip holds the client's attachment files too.\n"
             "Database on this server: dumped directly here. A zip holds the "
             "attachment files found in this server's file store.")
    db_name = fields.Char(
        string='Database Name', required=True, tracking=True,
        help="Name of the database to back up, e.g. aveliquor.qwiktech.io.")
    client_url = fields.Char(
        string='Client URL', tracking=True,
        help="Address of the client's site, e.g. https://aveliquor.qwiktech.io. "
             "Use the final address: the backup page is called with POST, which "
             "cannot follow a redirect.")
    master_password = fields.Char(
        string='Client Master Password', groups='base.group_system', copy=False,
        help="The client's master password (admin_passwd in its server "
             "configuration). Leave empty to use master_passwd from this "
             "server's configuration file, as the SaaS kit's own backups do.")
    client_verify_ssl = fields.Boolean(
        string="Verify Client's SSL Certificate", default=True,
        help="Leave on. Turn off only if the client's certificate is expired or "
             "self-signed and you accept that risk.")
    backup_format = fields.Selection(
        [('zip', 'Zip: database + attachment files (restorable from the database manager)'),
         ('dump', 'Dump: database only (pg_dump custom format)')],
        string='Backup Format', default='zip', required=True, tracking=True)

    # ==== Where ====
    storage_id = fields.Many2one(
        'acecloud.saas.storage', string='AceCloud Storage', required=True,
        ondelete='restrict', tracking=True, domain=[('state', '=', 'validated')],
        default=lambda self: self.env['acecloud.saas.storage'].search(
            [('state', '=', 'validated')], limit=1))
    storage_state = fields.Selection(related='storage_id.state', string='Storage State')

    # ==== When ====
    frequency_cycle = fields.Selection(
        CYCLES, string='Frequency Cycle', default='daily', required=True, tracking=True)
    backup_starting_time = fields.Datetime(
        string='Backup Starting Time', required=True, tracking=True,
        default=lambda self: self._default_starting_time(),
        help="The first backup runs at this time, the next ones every cycle after it.")
    next_run = fields.Datetime(string='Next Backup', readonly=True, copy=False)
    run_requested = fields.Boolean(readonly=True, copy=False)

    # ==== Retention ====
    enable_retention = fields.Boolean(
        string='Drop Old Backups', default=True, tracking=True,
        help="Delete this process's older backups from the bucket, keeping the newest ones.")
    retention = fields.Integer(
        string='Backup Retention Count', default=7, tracking=True,
        help="How many of the newest successful backups to keep in the bucket.")

    # ==== Notifications ====
    notify_on = fields.Selection(
        [('failure', 'Only when a backup fails'),
         ('always', 'After every backup'),
         ('never', 'Never')],
        string='Send E-mail', default='failure', required=True)
    notify_emails = fields.Char(
        string='E-mail To', default=lambda self: self.env.user.email,
        help="One or more addresses separated by commas.")

    # ==== Results ====
    detail_ids = fields.One2many('acecloud.saas.backup.detail', 'process_id', string='Backup Details')
    detail_count = fields.Integer(compute='_compute_detail_count')
    last_backup_date = fields.Datetime(string='Last Backup', readonly=True, copy=False)
    last_backup_state = fields.Selection(
        [('success', 'Succeeded'), ('failure', 'Failed')],
        string='Last Result', readonly=True, copy=False)
    last_backup_message = fields.Text(string='Last Message', readonly=True, copy=False)
    last_success_date = fields.Datetime(string='Last Successful Backup', readonly=True, copy=False)
    is_overdue = fields.Boolean(compute='_compute_is_overdue')
    server_time_limit = fields.Integer(compute='_compute_server_time_limit')

    # ==========================================================
    # Defaults, computes, constraints
    # ==========================================================

    def _default_starting_time(self):
        """Next 02:00 in the user's time zone, as naive UTC."""
        tz = pytz.timezone(self.env.user.tz or 'UTC')
        now_local = datetime.now(pytz.utc).astimezone(tz)
        run = tz.localize(datetime.combine(now_local.date(), dt_time(2, 0)))
        if run <= now_local:
            run = tz.localize(datetime.combine(now_local.date() + timedelta(days=1), dt_time(2, 0)))
        return run.astimezone(pytz.utc).replace(tzinfo=None)

    def _compute_detail_count(self):
        counts = dict(self.env['acecloud.saas.backup.detail']._read_group(
            [('process_id', 'in', self.ids)], ['process_id'], ['__count']))
        for rec in self:
            rec.detail_count = counts.get(rec, 0)

    @api.depends('state', 'last_success_date', 'backup_starting_time', 'frequency_cycle')
    def _compute_is_overdue(self):
        now = fields.Datetime.now()
        for rec in self:
            reference = rec.last_success_date or rec.backup_starting_time
            if rec.state != 'running' or not reference or not rec.frequency_cycle:
                rec.is_overdue = False
                continue
            step = CYCLE_STEPS[rec.frequency_cycle]
            rec.is_overdue = reference + step + step + timedelta(hours=1) < now

    def _compute_server_time_limit(self):
        """Seconds after which this server stops a background job (0 = never).

        Mirrors odoo/service/server.py: with workers the cron process is killed
        after limit_time_real_cron, where -1 means "use limit_time_real"; the
        threaded server applies limit_time_real_cron if > 0, else limit_time_real.
        """
        real = odoo_config['limit_time_real'] or 0
        cron = odoo_config['limit_time_real_cron']
        if odoo_config['workers']:
            limit = real if cron == -1 else (cron or 0)
        else:
            limit = cron if cron and cron > 0 else real
        for rec in self:
            rec.server_time_limit = max(limit, 0)

    @api.constrains('db_name')
    def _check_db_name(self):
        for rec in self:
            if not DB_NAME_RE.match(rec.db_name or ''):
                raise ValidationError(_(
                    "'%s' is not a valid database name: use letters, digits, dots, "
                    "hyphens and underscores only.", rec.db_name))

    @api.constrains('source', 'client_url')
    def _check_client_url(self):
        for rec in self:
            if rec.source == 'client' and rec.client_url and not CLIENT_URL_RE.match(rec.client_url):
                raise ValidationError(_(
                    "The client URL must start with https:// (or http://), for example "
                    "https://aveliquor.qwiktech.io."))

    @api.constrains('enable_retention', 'retention')
    def _check_retention(self):
        for rec in self:
            if rec.enable_retention and rec.retention < 1:
                raise ValidationError(_("Backup Retention Count must be at least 1."))

    @api.constrains('notify_on', 'notify_emails')
    def _check_notify_emails(self):
        for rec in self:
            if rec.notify_on == 'never':
                continue
            if not rec.notify_emails:
                raise ValidationError(_(
                    "Enter at least one e-mail address to notify, or set Send E-mail to Never."))
            for part in rec.notify_emails.split(','):
                if part.strip() and not single_email_re.match(part.strip()):
                    raise ValidationError(_("%s is not a valid e-mail address.", part.strip()))

    @api.onchange('source', 'db_name')
    def _onchange_suggest_client_url(self):
        """Client databases are named after their domain, so the URL is
        usually https:// plus the database name."""
        for rec in self:
            if (rec.source == 'client' and not rec.client_url and rec.db_name
                    and '.' in rec.db_name):
                rec.client_url = 'https://' + rec.db_name.strip()

    # ==========================================================
    # ORM
    # ==========================================================

    @api.model
    def _clean_vals(self, vals):
        vals = dict(vals)
        for name in ('db_name', 'master_password', 'notify_emails'):
            if isinstance(vals.get(name), str):
                vals[name] = vals[name].strip()
        if isinstance(vals.get('client_url'), str):
            vals['client_url'] = vals['client_url'].strip().rstrip('/')
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [self._clean_vals(vals) for vals in vals_list]
        for vals in vals_list:
            if not vals.get('name') or vals['name'] == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('acecloud.saas.backup.process') or 'New'
        return super().create(vals_list)

    def write(self, vals):
        vals = self._clean_vals(vals)
        res = super().write(vals)
        if {'frequency_cycle', 'backup_starting_time'} & set(vals):
            # A new schedule applies from the next slot after now.
            now = fields.Datetime.now()
            for rec in self.filtered(lambda p: p.state in ('confirm', 'running')):
                rec.next_run = next_slot(rec.backup_starting_time,
                                         CYCLE_STEPS[rec.frequency_cycle], now)
        return res

    def unlink(self):
        for rec in self:
            if rec.state not in ('draft', 'cancel'):
                raise UserError(_("Cancel backup process %s before deleting it.", rec.name))
            kept = rec.detail_ids.filtered(lambda d: d.status == 'success')
            if kept:
                raise UserError(_(
                    "Backup process %(name)s still has %(count)s backup(s) in AceCloud. "
                    "Delete them from its Backup Details first, or keep the process "
                    "cancelled.", name=rec.name, count=len(kept)))
        return super().unlink()

    # ==========================================================
    # Buttons
    # ==========================================================

    def _notification(self, title, message, kind, sticky=False):
        return self.env['acecloud.saas.storage']._notification(title, message, kind, sticky)

    def _check_ready(self):
        """Raise if this process cannot run a backup as it is set up."""
        self.ensure_one()
        if self.storage_id.state != 'validated':
            raise UserError(_(
                'AceCloud storage "%s" is not validated. Open it and press Test Connection.',
                self.storage_id.name))
        if self.source == 'client':
            if not self.client_url:
                raise UserError(_("Enter the client URL, e.g. https://aveliquor.qwiktech.io."))
            if not self._client_master_password():
                raise UserError(_(
                    "Enter the client's master password (admin_passwd in its server "
                    "configuration), or set master_passwd in this server's configuration file."))

    def action_confirm(self):
        for rec in self:
            if rec.state != 'draft':
                continue
            rec._check_ready()
            rec.write({
                'state': 'confirm',
                'next_run': rec.backup_starting_time,
            })
        return True

    def action_cancel(self):
        self.write({'state': 'cancel', 'run_requested': False})
        return True

    def action_draft(self):
        self.filtered(lambda p: p.state == 'cancel').write({'state': 'draft', 'next_run': False})
        return True

    def action_backup_now(self):
        """Queue a backup on the scheduler.

        The backup runs in the background job, not in this web request: a
        request is killed after limit_time_real (120 s by default), which a
        database plus its attachments can easily exceed.
        """
        self.ensure_one()
        if self.state == 'cancel':
            raise UserError(_("This backup process is cancelled. Reset it to Draft first."))
        self._check_ready()
        cron = self.env.ref('acecloud_saas_backup.ir_cron_acecloud_saas_backup', raise_if_not_found=False)
        if not cron or not cron.sudo().active:
            raise UserError(_(
                "The scheduled action \"AceCloud SaaS Backup: run backups\" is missing or "
                "archived. Reactivate it in Settings > Technical > Scheduled Actions."))
        self.write({'run_requested': True})
        cron.sudo()._trigger()
        return self._notification(
            _("Backup started"),
            _("The backup runs in the background and appears under Backup Details "
              "within a few minutes."),
            'info')

    def action_test_client(self):
        """Check the client's site answers and has the backup page. Does not
        take a backup: the master password and database name are only checked
        by a real backup (Backup Now)."""
        self.ensure_one()
        if self.source != 'client' or not self.client_url:
            raise UserError(_("Enter the client URL first."))
        ok, lines = self._probe_client()
        message = '\n'.join(lines)
        if ok:
            return self._notification(_("Client reachable"), message, 'success')
        return self._notification(_("Client check failed"), message, 'danger', sticky=True)

    def _probe_client(self):
        """(ok, report lines) for the client's site and backup page."""
        base = self.client_url
        verify = self.client_verify_ssl
        lines = []
        try:
            response = requests.post(
                base + '/web/webclient/version_info',
                json={'jsonrpc': '2.0', 'method': 'call', 'params': {}},
                timeout=CLIENT_CONNECT_TIMEOUT, verify=verify, allow_redirects=False)
        except requests.exceptions.SSLError as exc:
            return False, [_(
                "SSL error from %(url)s: %(error)s. Renew the client's certificate, "
                "or turn off Verify Client's SSL Certificate.", url=base, error=exc)]
        except requests.exceptions.RequestException as exc:
            return False, [_("Could not reach %(url)s: %(error)s", url=base, error=exc)]
        if response.status_code in REDIRECT_CODES:
            return False, [_(
                "%(url)s redirects to %(target)s. Use that address as the Client URL.",
                url=base, target=response.headers.get('Location', '?'))]
        try:
            version = (response.json().get('result') or {}).get('server_version')
            lines.append(_("The site answers (server version %s).", version or '?'))
        except (ValueError, AttributeError):  # requests' JSONDecodeError is a ValueError
            lines.append(_("The site answers, but not like an Odoo server; check the URL."))
        try:
            page = requests.get(base + BACKUP_PAGE, timeout=CLIENT_CONNECT_TIMEOUT,
                                verify=verify, allow_redirects=False)
        except requests.exceptions.RequestException as exc:
            return False, lines + [_("Could not open the backup page: %s", exc)]
        if page.status_code == 405:  # the route exists and only takes POST
            lines.append(_("The backup page is installed (SaaS Tool module)."))
            lines.append(_("The master password and database name are checked by the "
                           "first real backup: press Backup Now."))
            return True, lines
        if page.status_code == 404:
            return False, lines + [_(
                "The client has no backup page (%s). Install or upgrade the SaaS Tool "
                "module (wk_saas_tool) on the client.", BACKUP_PAGE)]
        return False, lines + [_("The backup page answered HTTP %s; expected 405.",
                                 page.status_code)]

    def action_view_details(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Backup Details'),
            'res_model': 'acecloud.saas.backup.detail',
            'view_mode': 'list,form',
            'domain': [('process_id', '=', self.id)],
            'context': {'create': False},
        }

    # ==========================================================
    # Scheduler
    # ==========================================================

    @api.model
    def _due_processes(self, now):
        return self.sudo().search([
            ('state', '!=', 'cancel'),
            '|', ('run_requested', '=', True),
            '&', ('state', 'in', ('confirm', 'running')), ('next_run', '<=', now),
        ], order='run_requested desc, next_run asc, id asc')

    @api.model
    def _cron_run_backups(self, commit=True):
        """Run one due (or requested) backup process, then queue the
        scheduled action again if more are due.

        One per run keeps each run well inside the server's time limit for
        background jobs, and a client that hangs only delays the others.
        `commit` is False only in tests, where committing is forbidden.
        """
        self.env['acecloud.saas.backup.detail'].sudo()._mark_interrupted_runs()
        self.env['acecloud.saas.storage']._disconnect_if_copied()
        now = fields.Datetime.now()
        due = self._due_processes(now)
        if not due:
            return True
        process = due[0]
        trigger = 'manual' if process.run_requested else 'scheduled'
        vals = {'run_requested': False}
        if process.state in ('confirm', 'running') and process.next_run and process.next_run <= now:
            # Move the schedule on before running, so a backup that dies
            # half-way is not retried (and e-mailed about) every few minutes.
            vals['next_run'] = next_slot(process.next_run, CYCLE_STEPS[process.frequency_cycle], now)
            if process.state == 'confirm':
                vals['state'] = 'running'
        process.write(vals)
        if commit:
            self.env.cr.commit()
        try:
            process._run_backup(trigger=trigger, commit=commit)
        except Exception:  # noqa: BLE001 - one broken process must not stop the others
            _logger.exception("AceCloud backup process %s crashed", process.name)
            if commit:
                self.env.cr.rollback()
        if commit:
            self.env.cr.commit()
        if len(due) > 1:
            self.env.ref('acecloud_saas_backup.ir_cron_acecloud_saas_backup').sudo()._trigger()
        return True

    # ==========================================================
    # The backup itself
    # ==========================================================

    def _run_backup(self, trigger='manual', commit=False):
        self.ensure_one()
        Detail = self.env['acecloud.saas.backup.detail'].sudo()
        storage = self.storage_id.sudo()
        now = fields.Datetime.now()
        base_vals = {
            'process_id': self.id,
            'storage_id': storage.id,
            'bucket_name': storage.bucket_name,
            'db_name': self.db_name,
            'source': self.source,
            'backup_format': self.backup_format,
            'trigger': trigger,
            'backup_date_time': now,
        }
        try:
            self._check_ready()
        except UserError as exc:
            detail = Detail.create(dict(base_vals, status='failure', date_end=now,
                                        message=exc.args[0]))
            self._finish(detail)
            return detail

        detail = Detail.create(dict(base_vals, status='running'))
        if commit:
            self.env.cr.commit()  # show the run as "Running" in Backup Details

        started = time.monotonic()
        work_dir = tempfile.mkdtemp(prefix='acecloud_saas_')
        client = None
        try:
            file_name = '%s_%s.%s' % (self.db_name, now.strftime(TIMESTAMP_FORMAT), self.backup_format)
            path = os.path.join(work_dir, file_name)
            if self.source == 'client':
                self._fetch_client_backup(path)
            else:
                self._dump_local_database(path)
            contents = self._verify_backup_file(path)
            size = os.path.getsize(path)
            checksum = self._sha256(path)
            key = storage._object_key(self.db_name, file_name)

            client = storage._get_client(read_timeout=300)
            client.upload_file(
                path, storage.bucket_name, key,
                ExtraArgs={'Metadata': {'sha256': checksum, 'odoo-database': self.db_name}},
                Config=TransferConfig(multipart_threshold=64 * MB,
                                      multipart_chunksize=64 * MB,
                                      max_concurrency=4))
            remote_size = client.head_object(Bucket=storage.bucket_name, Key=key)['ContentLength']
            if remote_size != size:
                raise UserError(_(
                    "Upload check failed: the local file is %(local)s bytes but the "
                    "bucket holds %(remote)s bytes.", local=size, remote=remote_size))
            detail.write({
                'status': 'success',
                'file_name': file_name,
                'object_key': key,
                'file_size': size,
                'sha256': checksum,
                'message': _("Uploaded and verified. %s", contents),
                'date_end': fields.Datetime.now(),
                'duration': time.monotonic() - started,
            })
        except Exception as exc:  # noqa: BLE001 - recorded in the details and e-mailed
            if isinstance(exc, UserError):  # an expected refusal: no traceback needed
                _logger.warning("AceCloud backup of %s (%s) failed: %s", self.db_name, self.name, exc)
            else:
                _logger.exception("AceCloud backup of %s (%s) failed", self.db_name, self.name)
            detail.write({
                'status': 'failure',
                'message': storage._describe_error(exc),
                'date_end': fields.Datetime.now(),
                'duration': time.monotonic() - started,
            })
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

        if detail.status == 'success':
            try:
                dropped = self._apply_retention()
                if dropped:
                    detail.message += ' ' + _("Removed %s old backup(s).", len(dropped))
            except Exception as exc:  # noqa: BLE001 - the backup itself succeeded
                _logger.warning("AceCloud retention failed for %s: %s", self.name, exc)
                detail.message += ' ' + _("Old backups were not cleaned up: %s",
                                          storage._describe_error(exc))
        self._finish(detail)
        return detail

    def _finish(self, detail):
        self._record_result(detail)
        self._send_notification(detail)

    # ---- getting the file ----

    def _client_master_password(self):
        return self.sudo().master_password or odoo_config.get('master_passwd') or ''

    def _fetch_client_backup(self, path):
        """Ask the client to build its backup and download it to `path`.

        The client's /saas/database/backup page (wk_saas_tool) answers 200
        either way: the backup as an attachment, or an error as plain text."""
        url = self.client_url + BACKUP_PAGE
        data = {
            'master_pwd': self._client_master_password(),
            'name': self.db_name,
            'backup_format': self.backup_format,
        }
        try:
            response = requests.post(
                url, data=data, stream=True, allow_redirects=False,
                timeout=(CLIENT_CONNECT_TIMEOUT, CLIENT_READ_TIMEOUT),
                verify=self.client_verify_ssl)
        except requests.exceptions.SSLError as exc:
            raise UserError(_(
                "SSL error from %(url)s: %(error)s. Renew the client's certificate, or "
                "turn off Verify Client's SSL Certificate.", url=self.client_url, error=exc))
        except requests.exceptions.Timeout:
            raise UserError(_(
                "%(url)s did not send the backup within %(minutes)s minutes.",
                url=self.client_url, minutes=CLIENT_READ_TIMEOUT // 60))
        except requests.exceptions.RequestException as exc:
            raise UserError(_("Could not reach %(url)s: %(error)s", url=self.client_url, error=exc))

        with closing(response):
            if response.status_code in REDIRECT_CODES:
                raise UserError(_(
                    "%(url)s redirects to %(target)s. Use that address as the Client URL.",
                    url=self.client_url, target=response.headers.get('Location', '?')))
            if response.status_code == 404:
                raise UserError(_(
                    "The client has no backup page (%s). Install or upgrade the SaaS Tool "
                    "module (wk_saas_tool) on the client.", BACKUP_PAGE))
            if response.status_code != 200:
                raise UserError(_("The client's backup page answered HTTP %(status)s: %(body)s",
                                  status=response.status_code, body=self._short_text(response)))
            if 'attachment' not in (response.headers.get('Content-Disposition') or ''):
                body = self._short_text(response)
                if 'Access Denied' in body or 'AccessDenied' in body:
                    raise UserError(_(
                        "The client refused the master password. Enter the client's "
                        "admin_passwd in Client Master Password. (%s)", body))
                raise UserError(_("The client could not make the backup: %s", body))
            expected = response.headers.get('Content-Length')
            received = 0
            with open(path, 'wb') as fh:
                for chunk in response.iter_content(chunk_size=MB):
                    if chunk:
                        fh.write(chunk)
                        received += len(chunk)
        if expected and expected.isdigit() and int(expected) != received:
            raise UserError(_(
                "The download from the client stopped early: %(received)s of "
                "%(expected)s bytes.", received=received, expected=expected))
        if not received:
            raise UserError(_("The client sent an empty backup."))

    @staticmethod
    def _short_text(response, limit=500):
        try:
            text = response.text or ''
        except Exception:  # noqa: BLE001
            return ''
        text = re.sub(r'<[^>]+>', ' ', text)
        return re.sub(r'\s+', ' ', text).strip()[:limit]

    def _dump_local_database(self, path):
        dbname = self.db_name
        if self.backup_format == 'zip':
            self._dump_zip(dbname, path)
        else:
            self._pg_dump(dbname, '--format=c', '--file=' + path)

    def _pg_dump(self, dbname, *args):
        """Run pg_dump and fail loudly. (odoo.service.db.dump_db does not check
        pg_dump's exit code for the dump format, so a truncated file would be
        uploaded as if it were good.)"""
        result = subprocess.run(
            [find_pg_tool('pg_dump'), '--no-owner', *args, dbname],
            env=exec_pg_environ(), stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False)
        if result.returncode:
            raise UserError(_("pg_dump failed: %s",
                              result.stderr.decode(errors='replace').strip()[-2000:]))

    @staticmethod
    def _manifest(dbname):
        """The manifest.json the database manager writes into a zip backup.

        Built here because odoo.service.db.dump_db_manifest refuses to run
        when the database manager is disabled (list_db = False)."""
        with closing(odoo.sql_db.db_connect(dbname).cursor()) as cr:
            pg_version = "%d.%d" % divmod(cr._obj.connection.server_version / 100, 100)
            cr.execute("SELECT name, latest_version FROM ir_module_module WHERE state = 'installed'")
            modules = dict(cr.fetchall())
        return {
            'odoo_dump': '1',
            'db_name': dbname,
            'version': odoo.release.version,
            'version_info': odoo.release.version_info,
            'major_version': odoo.release.major_version,
            'pg_version': pg_version,
            'modules': modules,
        }

    def _dump_zip(self, dbname, path):
        """Write the same archive as the database manager's backup
        (dump.sql + filestore/ + manifest.json), so it restores there unchanged.

        Images and PDFs are stored as they are instead of compressed again,
        which keeps the job inside the CPU limit for background jobs."""
        manifest = self._manifest(dbname)
        filestore = odoo_config.filestore(dbname)
        with tempfile.TemporaryDirectory(prefix='acecloud_sql_') as sql_dir:
            sql_path = os.path.join(sql_dir, 'dump.sql')
            self._pg_dump(dbname, '--file=' + sql_path)
            if not os.path.getsize(sql_path):
                raise UserError(_("pg_dump produced an empty database dump."))
            with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
                archive.write(sql_path, 'dump.sql')
                archive.writestr('manifest.json', json.dumps(manifest, indent=4))
                for root, _dirs, files in os.walk(filestore):
                    for name in sorted(files):
                        full_path = os.path.join(root, name)
                        if os.path.isfile(full_path):
                            archive.write(
                                full_path,
                                os.path.join('filestore', os.path.relpath(full_path, filestore)),
                                compress_type=self._zip_compression(full_path))

    @staticmethod
    def _zip_compression(path):
        """Already-compressed files (photos, PDFs, office files, archives) are
        stored as-is: deflating them again costs CPU and saves almost nothing."""
        try:
            with open(path, 'rb') as fh:
                head = fh.read(12)
        except OSError:
            return zipfile.ZIP_DEFLATED
        if head.startswith(INCOMPRESSIBLE_MAGIC) or head[4:8] == b'ftyp':  # ftyp: mp4/mov/heic
            return zipfile.ZIP_STORED
        return zipfile.ZIP_DEFLATED

    def _verify_backup_file(self, path):
        """Refuse a file that is not a complete backup of this database.
        Returns a short description of what it holds."""
        if self.backup_format == 'dump':
            with open(path, 'rb') as fh:
                if fh.read(5) != b'PGDMP':
                    raise UserError(_("The file is not a pg_dump custom-format dump."))
            return _("Database dump only (no attachment files).")
        try:
            with zipfile.ZipFile(path) as archive:
                names = archive.namelist()
                if 'dump.sql' not in names or 'manifest.json' not in names:
                    raise UserError(_(
                        "The zip has no dump.sql or manifest.json, so it is not a database backup."))
                manifest = json.loads(archive.read('manifest.json') or b'{}')
                if archive.getinfo('dump.sql').file_size == 0:
                    raise UserError(_("The zip's dump.sql is empty."))
        except zipfile.BadZipFile:
            # A zip's index is at its end: a cut-off download has none.
            raise UserError(_("The zip is incomplete or damaged (no zip index)."))
        if manifest.get('db_name') and manifest['db_name'] != self.db_name:
            raise UserError(_(
                "The backup is of database '%(got)s', not '%(want)s'.",
                got=manifest['db_name'], want=self.db_name))
        files = sum(1 for n in names if n.startswith('filestore/') and not n.endswith('/'))
        version = manifest.get('version') or '?'
        if files:
            return _("Database and %(files)s attachment files (server version %(version)s).",
                     files=files, version=version)
        return _("Database only: no attachment files were found for it (server version %s).",
                 version)

    @staticmethod
    def _sha256(path):
        digest = hashlib.sha256()
        with open(path, 'rb') as fh:
            for chunk in iter(lambda: fh.read(MB), b''):
                digest.update(chunk)
        return digest.hexdigest()

    # ---- after the upload ----

    def _apply_retention(self):
        """Delete this process's successful backups beyond the newest
        `retention`. Only files recorded in its Backup Details are touched."""
        self.ensure_one()
        if not self.enable_retention or self.retention < 1:
            return self.env['acecloud.saas.backup.detail']
        kept = self.detail_ids.filtered(lambda d: d.status == 'success' and d.object_key)
        kept = kept.sorted(lambda d: (d.backup_date_time, d.id), reverse=True)
        doomed = kept[self.retention:]
        for detail in doomed:
            detail._delete_remote_file(_("Dropped by the retention rule (keep the newest %s).",
                                         self.retention))
        return doomed

    def _record_result(self, detail):
        vals = {
            'last_backup_date': detail.date_end or fields.Datetime.now(),
            'last_backup_state': 'success' if detail.status == 'success' else 'failure',
            'last_backup_message': detail.message,
        }
        if detail.status == 'success':
            vals['last_success_date'] = detail.date_end
        self.sudo().write(vals)

    def _send_notification(self, detail):
        self.ensure_one()
        if self.notify_on == 'never' or not self.notify_emails:
            return
        if self.notify_on == 'failure' and detail.status == 'success':
            return
        template = self.env.ref('acecloud_saas_backup.mail_template_backup_result',
                                raise_if_not_found=False)
        if not template:
            return
        try:
            template.sudo().send_mail(detail.id, force_send=True)
        except Exception:  # noqa: BLE001 - a mail problem must not hide the backup result
            _logger.exception("Could not send the AceCloud backup notification")
