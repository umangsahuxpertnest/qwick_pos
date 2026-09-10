# -*- coding: utf-8 -*-
{
    'name': 'POS Valor Paytech Integration',
    'version': '18.0.1.0.0',
    'category': 'Point of Sale',
    'summary': 'Integrate Valor Paytech card payment terminals with Odoo POS',
    'description': """
POS Valor Paytech Integration
=============================
This module integrates Valor Paytech payment terminals with Odoo 18 Point of Sale
using the Valor Connect Wrapper API.

Features:
* Send sale amount directly to the physical terminal
* Real-time transaction status polling
* Cancel pending transactions
* Device online/offline status check
* Partial approval handling (auto-void or split tender)
* Refund support
* Full transaction audit log
* Sandbox / Production environment toggle

Requirements:
* Valor Paytech merchant account
* APP ID, APP Key, EPI, and Channel ID from Valor portal
* Physical Valor terminal (VL110 / VP500 / VP800 / VL300)
    """,
    'author': 'Your Company',
    'website': 'https://www.yourcompany.com',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'point_of_sale',
        'account',
    ],
    'data': [
        # Security
        'security/ir.model.access.csv',

        # Data
        'data/valor_data.xml',

        # Views
        'views/valor_terminal_views.xml',
        'views/valor_transaction_views.xml',
        'views/pos_payment_method_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_valor_paytech/static/src/js/valor_payment.js',
            'pos_valor_paytech/static/src/js/valor_terminal_menu.js',
            'pos_valor_paytech/static/src/xml/valor_templates.xml',
            'pos_valor_paytech/static/src/xml/valor_receipt.xml',
            'pos_valor_paytech/static/src/xml/valor_terminal_menu.xml',
        ],
    },
    'external_dependencies': {
        'python': ['requests'],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
