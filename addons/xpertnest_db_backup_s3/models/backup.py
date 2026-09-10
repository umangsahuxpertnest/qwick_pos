import subprocess
import os
import tempfile
import logging
from datetime import datetime

import boto3
from odoo import models, fields, api

_logger = logging.getLogger(__name__)


class LocalDBBackup(models.Model):
    _name = 'local.db.backup'
    _description = 'Local DB Backup to S3'

    name = fields.Char(default="Backup Config")

    # AWS Config
    aws_access_key = fields.Char(string="AWS Access Key", required=True)
    aws_secret_key = fields.Char(string="AWS Secret Key", required=True)
    bucket_name = fields.Char(string="S3 Bucket Name", required=True)
    folder_name = fields.Char(string="S3 Folder", default="xn_backup")

    # Remote DB Config
    db_host = fields.Char(string="DB Host", default="45.198.14.168")
    db_port = fields.Char(string="DB Port", default="5432")
    db_user = fields.Char(string="DB User", default="odoosaas")
    db_password = fields.Char(string="DB Password", default="odoosaas")

    # Select DBs
    db_names = fields.Text(
        string="Database Names",
        help="Enter DB names separated by comma (e.g. db1, db2). "
             "Leave empty to backup all databases."
    )

    generated_exception = fields.Text(string="Last Error", readonly=True)

    # ============================
    # FIND pg_dump
    # ============================
    def _get_pg_dump_path(self):
        """Find pg_dump v16, fallback to other versions"""
        # Check hardcoded v16 path first
        path_16 = '/usr/lib/postgresql/16/bin/pg_dump'
        if os.path.exists(path_16):
            return path_16
        # Search other versions
        for ver in ['17', '18', '15', '14']:
            path = f'/usr/lib/postgresql/{ver}/bin/pg_dump'
            if os.path.exists(path):
                return path
        # Fallback to PATH
        import shutil
        pg_path = shutil.which('pg_dump')
        if pg_path:
            return pg_path
        raise Exception(
            "pg_dump not found. Install postgresql-client-16: "
            "sudo apt install postgresql-client-16"
        )

    # ============================
    # MAIN CRON FUNCTION
    # ============================
    @api.model
    def run_backup(self):
        """Backup selected or all databases"""
        for rec in self.search([]):
            db_list = rec._get_databases()
            for db in db_list:
                try:
                    rec._backup_single_db(db)
                    _logger.info("Backup successful: %s", db)
                except Exception as e:
                    rec.generated_exception = str(e)
                    _logger.error("Backup failed for %s: %s", db, e)

    # ============================
    # GET DATABASE LIST
    # ============================
    def _get_databases(self):
        """Return selected DBs OR all DBs from remote server"""
        self.ensure_one()

        # If user defined DBs
        if self.db_names:
            return [
                db.strip() for db in self.db_names.split(',')
                if db.strip()
            ]

        # Else fetch all DBs from remote server
        pg_dump_path = self._get_pg_dump_path()
        psql_path = os.path.join(
            os.path.dirname(pg_dump_path), 'psql'
        )
        if not os.path.exists(psql_path):
            psql_path = 'psql'

        env = os.environ.copy()
        env['PGPASSWORD'] = self.db_password or ''
        env['PGSSLMODE'] = 'require'

        result = subprocess.run(
            [
                psql_path,
                '-h', self.db_host or '45.198.14.168',
                '-p', self.db_port or '5432',
                '-U', self.db_user or 'odoosaas',
                '-t', '-A',
                '-c',
                "SELECT datname FROM pg_database "
                "WHERE datistemplate = false;",
            ],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        if result.returncode != 0:
            raise Exception(f"Failed to list databases: {result.stderr}")

        EXCLUDE_DBS = ['postgres', 'template0', 'template1']
        return [
            db.strip()
            for db in result.stdout.splitlines()
            if db.strip() and db.strip() not in EXCLUDE_DBS
        ]

    # ============================
    # BACKUP SINGLE DB
    # ============================
    def _backup_single_db(self, db_name):
        """Backup one DB and upload to S3"""
        self.ensure_one()

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        temp_file = tempfile.NamedTemporaryFile(
            delete=False, suffix='.dump'
        )
        temp_file.close()

        try:
            pg_dump_path = self._get_pg_dump_path()

            cmd = [
                pg_dump_path,
                '--host', self.db_host or '45.198.14.168',
                '--port', self.db_port or '5432',
                '--username', self.db_user or 'odoosaas',
                '--no-owner',
                '--format', 'c',
                '--file', temp_file.name,
                '--dbname', db_name,
            ]

            env = os.environ.copy()
            env['PGPASSWORD'] = self.db_password or ''
            env['PGSSLMODE'] = 'require'

            result = subprocess.run(
                cmd,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            if result.returncode != 0:
                raise Exception(
                    f"pg_dump failed for {db_name}: {result.stderr}"
                )

            # Upload to S3
            s3 = boto3.client(
                's3',
                aws_access_key_id=self.aws_access_key,
                aws_secret_access_key=self.aws_secret_key
            )
            remote_path = (
                f"{self.folder_name}/{db_name}_{timestamp}.dump"
            )
            s3.upload_file(temp_file.name, self.bucket_name, remote_path)
            _logger.info(
                "Uploaded %s to s3://%s/%s",
                db_name, self.bucket_name, remote_path
            )

        finally:
            # Always clean up temp file
            if os.path.exists(temp_file.name):
                os.unlink(temp_file.name)