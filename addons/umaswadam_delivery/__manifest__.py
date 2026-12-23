# -*- coding: utf-8 -*-
{
    'name': 'UmaSwadam Delivery Charges',
    'summary': 'Delivery charge by the customer\'s PIN code zone, doubled for orders of 1 kg or more.',
    'description': """
Delivery charge for the UmaSwadam shop. Installed on umaswadam only.

- The customer's PIN code decides the zone, from India Post's district and state (umaswadam_pincode),
  so a mistyped city does not change the charge. When the PIN cannot be checked (India Post down, or
  another country), the typed city and state decide.
- Same city (a PIN in one of the "Same-city districts", or the company's city when that is empty):
  Rs 30.
- Another city in the company's state: Rs 35.
- Another state: Rs 90.
- An order of 1 kg or more pays double its zone's charge (Rs 60 / 70 / 180); a lighter order pays it once.
  The order weight is the products' Weight times their quantities, so products need a weight.
- Checkout offers only this charge. The customer cannot pick another method (such as a free
  "Standard delivery"), and a cart on another method goes back to checkout to get this charge.

The rates and the weight that doubles the charge are fields on the "Delivery charge" method, so they can
be changed without a code change.
    """,
    'author': 'Yogashna',
    'category': 'Sales/Sales',
    'version': '18.0.1.2.0',
    'license': 'LGPL-3',
    'depends': ['delivery', 'website_sale', 'umaswadam_pincode'],
    'data': [
        'views/delivery_carrier_views.xml',
    ],
    'post_init_hook': '_post_init_hook',
    'installable': True,
    'application': False,
    'auto_install': False,
}
