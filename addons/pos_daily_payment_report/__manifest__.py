# -*- coding: utf-8 -*-
{
    'name': 'Daily Payment Report',
    'version': '18.0.1.2.0',
    'category': 'Point of Sale',
    'summary': 'Day-wise collection (Cash, Card, Online, Total) and a bill-wise sale sheet with CGST / SGST, for any From / To dates',
    'description': """
Daily Payment Report
====================

A page in the Reports application (Reports > Daily Payment Report) that shows
how much money came in on each day, by payment mode:

* **Cash** - money taken into the cash drawer, after change given back.
* **Card** - card terminal and other bank payments.
* **Online** - UPI / QR / bank-transfer methods, plus website shop payments
  received online through a payment provider.
* **Total Collection** - Cash + Card + Online.

A **Bill-wise** view on the same page lists every counter bill of the period
(the Daily Sale Report): Date, Bill No., Customer Name, Total Bill Amount,
CGST, SGST, Payment Mode and Items Purchased. Bill No. runs on from 1 through
the financial year, in the order the bills were paid, and starts again at 1
when a new financial year begins; the printed receipt number is shown beside
it. Its Excel download keeps exactly those columns, with a filter on every
column and totals that follow the filter.

Sales put on a customer's account are money not yet received: they are shown
in their own column and kept out of the collection.

Filters: From date, To date (with Today / Yesterday / This Month / Last Month
shortcuts), counter, and whether website shop payments are included. The
figures can be downloaded as an Excel file or printed.

Each POS payment method has a "Daily Payment Report column" setting (Point of
Sale > Configuration > Payment Methods). Left empty, the column is chosen
automatically: cash-counted methods are Cash, customer-account methods are On
credit, QR-code methods and methods named UPI / Online / Paytm / PhonePe /
GPay / NEFT / IMPS and the like are Online, and every other bank method is
Card.

Design constraints
------------------

* **Read-only.** The report stores nothing and changes nothing; every figure
  is read from ``pos_payment`` (and ``payment_transaction``) when the page
  loads.
* **Matches the books.** Amounts are the payment lines Odoo posts to the
  journals at session close, so Cash reconciles with the cash journal and
  each counter's expected cash.
* **Local days.** A payment belongs to the day it was taken on the store's
  clock, not UTC.
* **Store-scoped.** Only the stores ticked in the company switcher are read;
  stores with different currencies are never added together.
    """,
    'author': 'Yogashna',
    'license': 'LGPL-3',
    # pos_reports_dashboard owns the Reports application this page sits in.
    'depends': ['point_of_sale', 'pos_reports_dashboard'],
    'data': [
        'views/pos_payment_method_views.xml',
        'views/daily_payment_report_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'pos_daily_payment_report/static/src/report/daily_payment_report.scss',
            'pos_daily_payment_report/static/src/report/daily_payment_report.js',
            'pos_daily_payment_report/static/src/report/daily_payment_report.xml',
        ],
    },
    'installable': True,
    'auto_install': False,
    'application': False,
}
