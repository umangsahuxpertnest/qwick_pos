# -*- coding: utf-8 -*-
{
    'name': 'UmaSwadam Lot Manufacturing Date',
    'summary': 'A manufacturing date on each lot, entered on the receipt.',
    'description': """
Manufacturing date for lots, umaswadam only.

* ``stock.lot.uma_mfg_date``: the date the goods of the lot were made.
* ``stock.move.line.uma_mfg_date``: the same date typed on a lot row of a receipt
  (the Receipts page of receipt_master shows the column wherever this module is
  installed). On Validate it is copied onto the lot, new or existing, unless the
  lot already has one.
* The lot form and list show the manufacturing and expiry dates (the expiry as a
  plain date, ``uma_expiry_date``, not stored) for every lot. Odoo's own
  Dates tab only appears for products with "Use Expiration Date", which these
  products do not use.

Kept in its own module because the field is new: the shared addons folder serves
other stores, and a field added to a shared module would break their databases
until each one is upgraded. A module that is not installed is not loaded.
    """,
    'author': 'Yogashna',
    'category': 'Inventory/Inventory',
    'version': '18.0.1.0.0',
    'license': 'LGPL-3',
    'depends': ['stock', 'product_expiry'],
    'data': [
        'views/stock_lot_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
