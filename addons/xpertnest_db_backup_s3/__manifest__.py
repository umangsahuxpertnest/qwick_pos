{
    'name': 'Local DB Backup to S3',
    'version': '1.0',
    'depends': ['base'],
    'data': [
        'security/ir.model.access.csv',

        'views/backup.xml',
    ],
    'installable': True,
}