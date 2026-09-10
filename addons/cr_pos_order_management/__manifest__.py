{
    'name': 'POS Order Management',
    'version': '1.0',
    'summary': 'Manage inactive POS orders, add random number generation, and restrict access to admin users.',
    'description': """
        This module adds functionality to manage inactive POS orders:
        - Adds an "Inactive Order" button in POS orders.
        - Creates a new menu "Inactive Orders" with an "Active Order" button.
        - Restricts access to the new menu and functionalities to admin users.
        - Adds a warning if the payment type is not cash.
        - Generates a random number for each POS order.
    """,
    'category': 'Point of Sale',
    'depends': [
        'point_of_sale',
        'base',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/pos_order_views.xml',
        'views/warning_wizard.xml',
    ],
    'demo': [],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}