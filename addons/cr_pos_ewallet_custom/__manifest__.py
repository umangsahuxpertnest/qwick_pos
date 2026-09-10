# -*- coding: utf-8 -*-

{
    'name': 'POS Custom Ewallet Redeem',
    'version': '18.0.1.0.2',
    'category': 'product',
    'sequence': 6,
    'summary': 'POS Custom Ewallet Redeem',
    'description': """POS Custom Ewallet Redeem.""",
    'depends': ['pos_loyalty'],
    "data": [
        
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'cr_pos_ewallet_custom/static/src/app/**/*',
        ],
    },
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
    'application': True,

}


