# -*- coding: utf-8 -*-

{
    'name': 'POS Product Package',
    'version': '18.0',
    'category': 'product',
    'sequence': 6,
    'summary': 'POS Product Package .',
    'description': """POS Product Package.""",
    'depends': ['base','web','product','point_of_sale','stock','cr_pos_packging_price'],
    "data": [
        "views/product_packaging.xml",
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'cr_pos_product_package/static/src/**/*',

        ],
    },
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
    'application': True,

}


