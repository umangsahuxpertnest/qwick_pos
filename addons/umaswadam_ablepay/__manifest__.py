# -*- coding: utf-8 -*-
{
    'name': 'UmaSwadam AblePay Payments',
    'summary': 'AblePay card, UPI and netbanking payments for the website shop.',
    'description': """
AblePay hosted-page payments for the UmaSwadam shop. Installed on umaswadam only.

- A Pay button on the shop's payment step, shown when AblePay is switched on.
- The browser return, the server webhook and a status check (every 10 minutes) all feed one
  confirmation path. A payment confirms the order once, and only when the AblePay hash is valid
  and the amount matches the order.
- Anything that does not match (amount, currency, a second payment for the same order) goes to
  "Needs review" and the order is not confirmed.
- Settings and the list of payment attempts sit under the AblePay menu.
    """,
    'author': 'Yogashna',
    'category': 'Website/Website',
    'version': '18.0.1.0.3',
    'license': 'LGPL-3',
    'depends': ['website_sale'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_cron.xml',
        'views/ablepay_config_views.xml',
        'views/ablepay_transaction_views.xml',
        'views/ablepay_templates.xml',
        'views/shop_payment_templates.xml',
        'views/ablepay_menus.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
