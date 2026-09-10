# -*- coding: utf-8 -*-
{
    'name': 'Product Sales Price Update History',
    'category': 'Sales',
    'summary': 'This module help you to record product sales price update history | product previous sales price history | Sale Price Update History | Sales previous price',
    'description': """
This module help you to record product sales price update history.
""",
    'author': 'Preway IT Solutions',
    'version': '18.0.1.0.2',
    'depends': ['sale_management','hn_utility'],
    "data": [
        'security/ir.model.access.csv',
        'security/product_security.xml',
        'views/res_config_setting_view.xml',
        'views/product_view.xml',
        'views/sales_price_history_view.xml',
    ],
    'price': 30.0,
    'currency': 'EUR',
    'installable': True,
    'auto_install': False,
    "license": "LGPL-3",
    'live_test_url': 'https://youtu.be/Cnafamst7Mc',
    "images":["static/description/Banner.png"],
}
