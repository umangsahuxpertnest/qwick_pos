# -*- coding: utf-8 -*-
{
    'name': 'UmaSwadam Customer Mails',
    'summary': 'Welcome mail on sign-up; payment mail with the invoice PDF for AblePay orders.',
    'description': """
Customer mails for the UmaSwadam shop. Installed on umaswadam only.

- Welcome mail: Odoo sends one when a customer signs up. This module replaces its text with the
  UmaPrasad mail (sign-in link, and the delivery details that the delivery charge needs).
- Payment mail: when an AblePay payment confirms an order, the order is invoiced and posted, and the
  customer gets one mail with the invoice PDF, the amount paid and the payment details (AblePay
  transaction, payment mode, date, balance due). It replaces the plain order confirmation mail for
  orders paid online.
- Invoice PDF: the UmaPrasad look (maroon, cream and gold), with the payment details.

Mail goes out through the outgoing mail server. Without one, the mails stay in the queue.
    """,
    'author': 'Yogashna',
    'category': 'Website/Website',
    'version': '18.0.1.0.0',
    'license': 'LGPL-3',
    'depends': ['auth_signup', 'account', 'umaswadam_ablepay'],
    'data': [
        'data/mail_templates.xml',
        'views/mail_templates.xml',
        'report/invoice_report.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
