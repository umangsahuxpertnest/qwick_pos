# -*- coding: utf-8 -*-
# Part of Creyox Technologies
{
    'name': 'Product Barcode Scanner',
    'version': '18.0',
    'category': 'product',
    'sequence': 6,
    'summary': 'Utility .',
    'description': """Utility.""",
    'depends': ['setu_inventory_count_management','web', 'barcodes'],
    'data': [
         'views/cr_inentory_count_session.xml',
         'views/product_template_inherited.xml',

    ],
    'assets': {
                'web.assets_backend': [
                'cr_product_barcode_scanner/static/src/**'
            ],
        },
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
    'application': True,

}


