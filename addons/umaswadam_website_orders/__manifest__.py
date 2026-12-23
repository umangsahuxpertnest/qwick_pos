# -*- coding: utf-8 -*-
{
    'name': 'UmaSwadam Website Orders',
    'summary': 'Website orders: their own back-end menu, highlighted in Sales, and a Website Customers filter.',
    'description': """
Website orders for umaswadam, in their own back-end menu.

The menu lists every sale order that came from the website and has left the cart
(quotations and confirmed orders). Carts that were never checked out stay out of the list.
Orders are created by the shop, so the list does not offer "New".

Website orders stand out in the Sales lists (website_highlight_views.xml):
- Orders checked out on the website are green and bold in Quotations and Sales Orders.
- A "Website" column and a "From Website" pill on the form and the kanban card mark every record from
  the website.
- There is a "Website Orders" filter in the Sales search and a "Website Customers" filter in the
  customer search.

The Website and Invoicing cards are put back on the home screen for umaswadam databases only
(website_app.js).
main_menu keeps them hidden everywhere else.
Meant for umaswadam only.
    """,
    'author': 'Yogashna',
    'category': 'Sales/Sales',
    'version': '18.0.1.4.0',
    'license': 'LGPL-3',
    'depends': ['website_sale', 'sales_team', 'main_menu'],
    'data': [
        'views/website_orders_menu.xml',
        'views/website_highlight_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'umaswadam_website_orders/static/src/website_app/website_app.js',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
