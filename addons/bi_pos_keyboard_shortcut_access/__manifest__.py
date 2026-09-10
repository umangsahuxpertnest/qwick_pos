# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.
{
    "name" : "Keyboard Shortcut Access in POS",
    "version" : "18.0.0.0",
    "category" : "Point of Sale",
    "summary": 'Pos keyboard shortcut access point of sale shortcut access custom pos keyboard shortcuts pos keyboard shortcut pos screen shortcut pos shortcut keys pos product screen pos order screen shortcut point of sale keyboard shortcuts pos payment shortcut key',
    "description": """
        
        POS Keyboard Shortcut Odoo App helps users to access point of sale using keyboard. User can perform all the standard operations effectively, just by using keyboards, It will reduce your times and efforts.

    """,
    "author": "BROWSEINFO",
    "price": 25,
    "currency": 'EUR',
    'website': "https://www.browseinfo.com/demo-request?app=bi_pos_keyboard_shortcut_access&version=18&edition=Community",
    "depends" : ['base','point_of_sale'],
    "data": [
        'security/ir.model.access.csv',
        'data/data.xml',
        'views/custom_pos_view.xml',
        'views/shortcut_access_view.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'bi_pos_keyboard_shortcut_access/static/src/app/store/models.js',
            'bi_pos_keyboard_shortcut_access/static/src/app/screens/product_screen/product_screen.js',
            'bi_pos_keyboard_shortcut_access/static/src/app/screens/product_screen/shortcut_list_screen.xml',
            'bi_pos_keyboard_shortcut_access/static/src/app/generic_components/numpad/numpad.js',
            'bi_pos_keyboard_shortcut_access/static/src/app/generic_components/numpad/numpad.xml',
            'bi_pos_keyboard_shortcut_access/static/src/app/screens/partner_list/partner_list.js',
            'bi_pos_keyboard_shortcut_access/static/src/app/screens/receipt_screen/receipt_screen.js',
            'bi_pos_keyboard_shortcut_access/static/src/app/screens/ticket_screen/ticket_screen.js',
            'bi_pos_keyboard_shortcut_access/static/src/app/screens/payment_screen/payment_screen.js',
        ],
    },
    'license':'OPL-1',
    'installable': True,
    'auto_install': False,
    'live_test_url': 'https://www.browseinfo.com/demo-request?app=bi_pos_keyboard_shortcut_access&version=18&edition=Community',
    "images":['static/description/POS-Keyboard-Shortcut-Access-Banner.gif'],
}
