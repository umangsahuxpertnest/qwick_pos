# -*- coding: utf-8 -*-
{
    'name': 'POS Product Cost Price',
    'version': '1.0',
    'author': 'Preway IT Solutions',
    'category': 'Point of Sale',
    'depends': ['point_of_sale'],
    'summary': 'This apps helps you show product cost price on pos and restrict to validate pos order if sale price below cost validation | Pos Product Cost Price Validate | Allow product cost price and cost price validation',
    'description': """
- Odoo POS Product Cost Price
    """,
    'data': [
        'views/pos_config_view.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'pw_pos_product_cost/static/src/js/order_widget.js',
            'pw_pos_product_cost/static/src/js/pos_store.js',
            'pw_pos_product_cost/static/src/xml/**/*',
        ],
    },
    'price': 10.0,
    'currency': "EUR",
    'application': True,
    'installable': True,
    'live_test_url': '',
    "license": "LGPL-3",
    "images":["static/description/Banner.png"],
}
