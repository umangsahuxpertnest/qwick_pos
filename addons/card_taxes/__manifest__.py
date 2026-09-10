# -*- coding: utf-8 -*-

{
    'name': 'POS Packaging Price',
    'version': '18.0.1.0.2',
    'category': 'product',
    'sequence': 6,
    'summary': 'POS Packaging Price .',
    'description': """POS Packaging Price.""",
    'depends': ['base','web','product','hn_utility','point_of_sale','stock','pos_hr','base_setup','bi_pos_bank_charges'],
    "data": [
        "views/res_configure.xml"
    ],


'assets': {
        'point_of_sale._assets_pos': [
            'card_taxes/static/src/app/**/*',
            ('remove', 'card_taxes/static/src/app/screens/customer_display/**/*'),
            'card_taxes/static/src/overrides/**/*',
        ],
        'point_of_sale.customer_display_assets': [
             'card_taxes/static/src/app/screens/customer_display/**/*',
        ],
    },

    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
    'application': True,

}


