# -*- coding: utf-8 -*-
{
    'name': 'UmaSwadam Pincode Address',
    'summary': 'Checkout and address forms: the city and state are filled from an Indian pincode.',
    'description': """
Pincode help for the UmaSwadam shop. Installed on umaswadam only.

- Checkout and the customer's address form: type a 6-digit Indian pincode and the city and state are filled
  in from the postal lookup. The customer can still change them before saving.
- A pincode that is not 6 digits, or not found, is shown under the field. Nothing is filled then.
- Checkout and the customer's details page refuse an Indian pincode that is not 6 digits or that India Post
  does not know. A saved delivery address with such a pincode is sent back to be corrected at checkout.
  When India Post cannot be reached, the pincode is accepted, so a sale is never blocked by it.
- Other countries are not changed.

The lookup is the India Post pincode service. Each answer is saved (Pincode places), so a pincode is asked
only once; the delivery charge and the product page's delivery check use the same answers.
    """,
    'author': 'Yogashna',
    'category': 'Website/Website',
    'version': '18.0.1.1.0',
    'license': 'LGPL-3',
    'depends': ['website_sale'],
    'data': [
        'security/ir.model.access.csv',
    ],
    'assets': {
        'web.assets_frontend': [
            'umaswadam_pincode/static/src/js/pincode_fill.js',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
