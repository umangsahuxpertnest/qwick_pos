# -*- coding: utf-8 -*-
# Part of Creyox Technologies
{
    'name': "Product Restock Barcode",
    'version': '18.0',
    'category': 'product',
    'sequence': 6,
    'summary': 'Utility .',
    'description': """Utility.""",
    'depends': ['web', 'barcodes','stock','point_of_sale'],
    'data': [
         'security/ir.model.access.csv',
         'views/product_template.xml',
         'views/product_restock.xml',
    ],
    'assets': {
                'web.assets_backend': [
                'cr_restock_barcode/static/src/**'
            ],
        },
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
    'application': True,

}


