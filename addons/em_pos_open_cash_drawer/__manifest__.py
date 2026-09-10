# -*- coding: utf-8 -*-

{
    'name': 'POS Open Cash Drawer (counter agent)',
    'version': '18.0.8.0.0',
    'category': 'Point of Sale',
    'sequence': 6,
    'author': 'ErpMstar Solutions',
    'summary': 'One-click "Open Cash Drawer" button that pulses the USB '
               'receipt printer via the local counter agent - paperless.',
    'description': """
Open Cash Drawer for Point of Sale (cloud / SaaS friendly)
==========================================================
Adds an "Open Cash Drawer" button to the POS product and payment screens.

Because Odoo runs in the cloud (SaaS) and the printers are at the stores, the
button calls a small cash-drawer agent running on the cashier's OWN Windows
counter PC (listening on http://localhost:8080/open). The agent sends the
ESC/POS drawer-kick to the USB receipt printer -- no receipt, no paper feed.

The request always goes to the counter's own localhost, so each PC opens its
own drawer and there is nothing per-store/per-account to map in Odoo. If the
agent isn't running, a non-blocking notification is shown instead of an error.
""",
    'depends': ['point_of_sale'],
    'data': [
        'views/views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'em_pos_open_cash_drawer/static/src/**/*',
        ],
    },
    'images': [
        'static/description/product.jpg',
    ],
    'installable': True,
    'website': '',
    'auto_install': False,
    'price': 20,
    'currency': 'EUR',
}
