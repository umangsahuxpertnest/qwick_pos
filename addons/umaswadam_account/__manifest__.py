# -*- coding: utf-8 -*-
{
    'name': 'UmaSwadam Account',
    'summary': 'Shop sign-in for customers, and the after-sign-up redirect to the information page.',
    'description': """
Sign-in and sign-up for the UmaSwadam shop. Installed on umaswadam only.

Sign-in (/account/login): the form posts to /account/login/submit. A wrong password stays on the
shop's page, and the customer's redirect (for example back to checkout) is kept. Staff accounts
are sent to the staff sign-in screen (/web/login), never signed in here.

A signed-out visitor who is sent to the staff screen for a shop page (/my, /shop/checkout, ...)
goes to the shop's sign-in page instead.

Sign-up: Odoo sends every newly signed-up portal account to /my. A customer who came from checkout
(the redirect is kept on the sign-in and create-account pages) goes back to checkout. Any other new
customer goes to My Account > Contact Details (/my/account?welcome=1), where they fill in the
details that the delivery charge needs (city, state and PIN code).

My Account > Delivery addresses (/my/addresses): a customer adds, edits and removes delivery addresses. The
checkout offers them. Removing archives the address (past orders keep it), and not while it is in an open cart.
The PIN code must be one India Post knows, the same rule as checkout (umaswadam_pincode), because the PIN code
decides the delivery charge. When India Post cannot be reached the PIN code is accepted.
Name changes stay with the shop once an invoice exists (a core Odoo rule).

Checkout: the UmaSwadam website's Customer Accounts is set to Mandatory (no guest checkout) by the
18.0.1.2.0 migration.
    """,
    'author': 'Yogashna',
    'category': 'Website/Website',
    'version': '18.0.1.5.1',
    'license': 'LGPL-3',
    'depends': ['auth_signup', 'website', 'portal', 'umaswadam_pincode'],
    'data': [
        'views/portal_addresses.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
