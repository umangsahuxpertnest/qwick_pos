from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError


def human_size(num_bytes):
    size = float(num_bytes or 0)
    for unit in ('B', 'KB', 'MB', 'GB'):
        if size < 1024:
            return '%d B' % size if unit == 'B' else '%.1f %s' % (size, unit)
        size /= 1024
    return '%.1f TB' % size


class AceCloudSaasBackupDetail(models.Model):
    _name = 'acecloud.saas.backup.detail'
    _description = 'AceCloud Backup Details'
    _order = 'backup_date_time desc, id desc'

    process_id = fields.Many2one(
        'acecloud.saas.backup.process', string='Backup Process', required=True,
        ondelete='cascade', index=True, readonly=True)
    company_id = fields.Many2one(related='process_id.company_id')
    storage_id = fields.Many2one('acecloud.saas.storage', string='AceCloud Storage',
                                 readonly=True, ondelete='set null')
    bucket_name = fields.Char(string='Bucket', readonly=True)
    db_name = fields.Char(string='Database', readonly=True, index=True)
    source = fields.Selection(
        [('client', 'SaaS client'), ('local', 'This server')], readonly=True)
    backup_format = fields.Selection([('zip', 'Zip'), ('dump', 'Dump')],
                                     string='Format', readonly=True)
    trigger = fields.Selection(
        [('scheduled', 'Scheduled'), ('manual', 'Backup Now')], readonly=True)
    status = fields.Selection(
        [('running', 'Running'), ('success', 'Success'), ('failure', 'Failure'),
         ('dropped', 'Dropped')],
        string='Status', readonly=True, index=True,
        help="Dropped: the file was deleted from the bucket, by the retention "
             "rule or by hand.")
    backup_date_time = fields.Datetime(string='Backup Time', readonly=True)
    date_end = fields.Datetime(string='Finished', readonly=True)
    duration = fields.Float(string='Duration (s)', digits=(16, 1), readonly=True)
    file_name = fields.Char(string='File Name', readonly=True)
    object_key = fields.Char(string='File in Bucket', readonly=True)
    # Float, not Integer: an Integer column is int4 and overflows at 2 GB.
    file_size = fields.Float(string='Size (bytes)', digits=(20, 0), readonly=True)
    file_size_display = fields.Char(string='Size', compute='_compute_file_size_display')
    sha256 = fields.Char(string='SHA-256', readonly=True)
    message = fields.Text(readonly=True)

    @api.depends('file_size')
    def _compute_file_size_display(self):
        for rec in self:
            rec.file_size_display = human_size(rec.file_size) if rec.file_size else False

    @api.depends('db_name', 'backup_date_time')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = '%s %s' % (
                rec.db_name or '',
                fields.Datetime.to_string(rec.backup_date_time) if rec.backup_date_time else '')

    def _mark_interrupted_runs(self):
        """Close runs left "Running" by a server process that died.

        Odoo never runs the same scheduled action twice at once, so when the
        backup job starts, nothing else can still be running a backup: any
        "Running" row is from a process that was killed or restarted.
        """
        stale = self.search([('status', '=', 'running')])
        if stale:
            stale.write({
                'status': 'failure',
                'date_end': fields.Datetime.now(),
                'message': _(
                    "Interrupted: the server process stopped before the backup "
                    "finished (restart, crash, or the server's time limit for "
                    "background jobs). If this repeats, raise limit_time_real_cron "
                    "in the server configuration, or choose the Dump format."),
            })
            for detail in stale:
                detail.process_id._finish(detail)
        return stale

    def _check_downloadable(self):
        self.ensure_one()
        if self.status != 'success' or not self.object_key:
            raise UserError(_("This backup is not available in the bucket."))
        if not self.storage_id:
            raise UserError(_("The AceCloud storage of this backup was deleted."))

    def action_download(self):
        """Open a link to the file that is valid for one hour."""
        self.ensure_one()
        self._check_downloadable()
        client = self.storage_id._get_client()
        url = client.generate_presigned_url(
            'get_object',
            Params={'Bucket': self.bucket_name, 'Key': self.object_key},
            ExpiresIn=3600)
        return {'type': 'ir.actions.act_url', 'url': url, 'target': 'new'}

    def action_delete_file(self):
        for rec in self:
            rec._check_downloadable()
            rec._delete_remote_file(_("Deleted from the bucket by %s.", self.env.user.name))
        return True

    def _delete_remote_file(self, reason, client=None):
        """Delete this backup's file from the bucket and mark it Dropped.
        One object at a time: DeleteObjects needs a checksum header that
        several S3-compatible stores do not accept from recent botocore."""
        self.ensure_one()
        client = client or self.storage_id._get_client()
        client.delete_object(Bucket=self.bucket_name, Key=self.object_key)
        self.write({
            'status': 'dropped',
            'message': '%s\n%s' % (self.message or '', reason) if self.message else reason,
        })

    def unlink(self):
        if any(rec.status in ('success', 'running') for rec in self):
            raise UserError(_(
                "A successful backup's row can only be removed after its file is "
                "deleted (Delete button), so no file is left in the bucket that "
                "nothing points to."))
        return super().unlink()

    @api.autovacuum
    def _gc_old_details(self):
        """Rows of files already removed from the bucket are kept a year."""
        limit = fields.Datetime.now() - timedelta(days=365)
        self.search([('status', 'in', ('dropped', 'failure')),
                     ('backup_date_time', '<', limit)]).unlink()
