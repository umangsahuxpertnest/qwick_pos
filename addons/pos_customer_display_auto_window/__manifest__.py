# -*- coding: utf-8 -*-
{
    'name': 'POS Customer Display - Full Screen Window',
    'summary': 'Opens the PoS Customer Display in a separate full-screen window, '
               'on the secondary monitor when there is one.',
    'description': """
Odoo opens the local Customer Display in a hard-coded 800x600 pop-up. This
module keeps the same Customer Display button, but:

* detects the screen size and opens the display window at that size,
* puts it on the secondary monitor when a second screen is connected,
* hands focus back to the register so the display does not cover the PoS,
* re-uses (and re-focuses) the same window instead of stacking pop-ups.

Nothing opens on its own — the window appears only when the cashier presses
the Customer Display button.
""",
    'category': 'Point of Sale',
    'version': '18.0.1.0.0',
    'license': 'LGPL-3',
    'depends': ['point_of_sale'],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_customer_display_auto_window/static/src/js/customer_display_window.js',
            'pos_customer_display_auto_window/static/src/js/navbar.js',
        ],
    },
    'installable': True,
    'auto_install': False,
}
