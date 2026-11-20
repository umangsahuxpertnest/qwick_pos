{
    'name': 'AceCloud SaaS Backup',
    'version': '18.0.1.0.0',
    'summary': 'Back up SaaS client databases (and this server) to AceCloud S3 '
               'object storage, one Backup Process per database.',
    'description': """
AceCloud SaaS Backup
====================
Backs up the client databases of the SaaS to an AceCloud S3 bucket. Install it
on the SaaS master. The screens follow the SaaS kit's own backup module: you
register the storage once, then create one **Backup Process** per database.

AceCloud Storages (Configuration)
---------------------------------
The bucket: endpoint, region, bucket, folder, access key and secret key.
**Test Connection** uploads, reads, lists and deletes a probe file, explains
the first refusal, and marks the storage **Validated**. Only validated
storages can be used by a backup process.

Backup Processes
----------------
One per database, numbered ACB0001, ACB0002... Draft > Confirmed > Running >
Cancelled, like the kit's backup processes.

* **Source**

  - *SaaS client*: the client builds the backup itself through its
    ``/saas/database/backup`` page (SaaS Tool module ``wk_saas_tool``, the same
    page the kit's backups use) and this server downloads it. A zip holds the
    client's database **and** its attachment files.
  - *This server*: a database on this server, dumped directly (for example
    the master's own database).

* **Schedule**: twice a day, daily, weekly, monthly or yearly, from a starting
  time. Runs in Odoo's scheduler; no system crontab, no master password in a
  crontab line.
* **Retention**: keep the newest N backups of the process and delete older
  ones from the bucket. Only files this process uploaded are ever deleted.
* **Backup Details**: every run, with Download (a link valid for one hour) and
  Delete. Failures are e-mailed.

Each upload is checked: the zip must be complete and contain the database, the
size in the bucket must match, and the SHA-256 is recorded.

Safety
------
* Only Settings administrators see this app. Keys and master passwords are
  readable by Settings administrators only.
* A copied or restored database never uploads into the original's bucket: the
  storages notice the database name changed, go back to Draft and the backup
  processes are cancelled. Neutralised databases do the same.
""",
    'author': 'Xpertnest',
    'website': 'https://www.xpertnest.com',
    'license': 'LGPL-3',
    'category': 'Administration',
    'depends': ['base', 'mail'],
    'external_dependencies': {'python': ['boto3']},
    'data': [
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'data/ir_cron_data.xml',
        'data/mail_template_data.xml',
        'views/acecloud_storage_views.xml',
        'views/backup_detail_views.xml',
        'views/backup_process_views.xml',
        'views/menus.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
