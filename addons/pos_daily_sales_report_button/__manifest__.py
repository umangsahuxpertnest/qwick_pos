# -*- coding: utf-8 -*-
{
    'name': 'POS Daily Sales Report Button',
    'version': '18.0.1.0.0',
    'category': 'Point of Sale',
    'summary': 'Adds a Daily Sales Report button to the POS Actions on the product screen',
    'description': """
Adds a "Daily Sales Report" button to the POS Actions menu (control buttons) on
the product screen. It reuses the native Sale Details report (the same report as
the "Daily Sale" entry in the hamburger menu) so the cashier can print the
sales report of the current session directly from the order screen.
    """,
    'author': 'Yogashna',
    'depends': ['point_of_sale', 'bi_pos_closed_session_reports'],
    'data': [],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_daily_sales_report_button/static/src/js/daily_sales_report_button.js',
            'pos_daily_sales_report_button/static/src/xml/daily_sales_report_button.xml',
        ],
    },
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'LGPL-3',
}
