# -*- coding: utf-8 -*-
{
    'name': 'UmaSwadam Delivery Charges',
    'summary': 'Delivery charge by the customer\'s city and state, per weight step.',
    'description': """
Delivery charge for the UmaSwadam shop. Installed on umaswadam only.

- The customer's PIN code decides the zone, from India Post's district and state (umaswadam_pincode),
  so a mistyped city does not change the charge. When the PIN cannot be checked (India Post down, or
  another country), the typed city and state decide.
- Same city (a PIN in one of the "Same-city districts", or the company's city when that is empty):
  Rs 25 per step.
- Another city in the company's state: Rs 30 per step.
- Another state: Rs 60 per step.
- A step is 1 kg and a started step is charged: 1 kg = 1 step, 1.5 kg = 2 steps, 2 kg = 2 steps.
- Checkout offers only this charge. The customer cannot pick another method (such as a free
  "Standard delivery"), and a cart on another method goes back to checkout to get this charge.

The rates and the step size are fields on the "Delivery charge" method, so they can be changed
without a code change.
    """,
    'author': 'Yogashna',
    'category': 'Sales/Sales',
    'version': '18.0.1.1.0',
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
