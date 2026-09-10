# -*- coding: utf-8 -*-

{
    'name': 'POS Custom Product Search',
    'version': '18.0.1.0.2',
    'category': 'product',
    'sequence': 6,
    'summary': 'POS Custom Product Search',
    'description': """POS Custom Product Search.""",
    'depends': ['point_of_sale'],
    "data": [
        
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'cr_pos_search_product_custom/static/src/app/**/*',
            'cr_pos_search_product_custom/static/src/overrides/**/*',
            'cr_pos_search_product_custom/static/src/css/**/*',
        ],
    },
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
    'application': True,

}


