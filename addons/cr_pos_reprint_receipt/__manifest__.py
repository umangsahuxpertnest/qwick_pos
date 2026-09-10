{
    'name': 'POS Reprint Receipt',
    'version': '18.0.1.0.0',
    'category': 'Point of Sale',
    'summary': 'Dedicated "Reprint Receipt" button to print a duplicate copy of any receipt',
    'description': """
POS Reprint Receipt
===================
Adds a dedicated "Reprint Receipt" button in the POS interface that lets the
cashier quickly print a duplicate copy of a receipt without recreating the order.

Features
--------
* Dedicated "Reprint Receipt" button in the POS control buttons (Actions).
* Reprint the receipt of any previous (paid) order by searching and selecting it
  by order number, receipt number, date or customer.
* The reprinted receipt matches the original format exactly (store info, order
  number, date/time, items, taxes, discounts, payments and total).
* Does not create a new order or alter existing sales data.
* Multiple reprints are allowed; each reprint is tracked on the order.
* The button can be enabled/disabled per Point of Sale from the POS settings.
""",
    'author': 'Custom',
    'depends': ['point_of_sale'],
    'data': [
        'views/res_config_settings_views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'cr_pos_reprint_receipt/static/src/reprint_receipt_button.js',
            'cr_pos_reprint_receipt/static/src/reprint_receipt_button.xml',
        ],
    },
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
}
