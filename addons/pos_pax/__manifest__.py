# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    "name": "POS PAX",
    "version": "18.0.0.2.3",
    "sequence": 3,
    "category": "Point of Sale",
    "author": "Darshan | Xpertnest",
    "summary": "Integrate your POS with a PAX POS payment terminal",
    "description": """
        The aim is to have a complete module for payment via PAX Pos terminal.
        ====================================================================

        The following topics are covered by this module:
        ------------------------------------------------------
            * Add/remove PAX POS Termianl devices
            * Attach Device to shop
            * Warranty concept
            * Repair quotation report
            * Notes for the technician and for the final customer
    """,
    "depends": ["point_of_sale"],
    "data": [ 
        "security/ir.model.access.csv",
        "views/main_menu.xml",
        "views/pos_payment_method_view.xml",
        # "views/res_config_settings.xml"
    ],
    "images": [
        "static/description/icon.png",
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_pax/static/src/app/**/*',
            'pos_pax/static/src/models/**/*',
        ],
    },
    # "demo": [],
    "installable": True,
    "application": True,
    "license": "LGPL-3",
}
