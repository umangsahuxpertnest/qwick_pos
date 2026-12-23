# -*- coding: utf-8 -*-
{
    'name': 'UmaSwadam Purchase',
    'summary': 'Round Off on purchase orders and vendor bills; GST-inclusive purchase prices; '
               'one GST per new product.',
    'description': """
Purchase settings for UmaSwadam. Installed on umaswadam only.

Round Off (Purchase > Configuration > Settings > Invoicing > Round Off Totals): the total of
every purchase order and vendor bill is rounded to the nearest rupee. Paise of 0.50 or more round
up, 0.49 or less round down. The difference shows as its own "Round Off" line above the Total.
Untaxed, SGST and CGST do not change. Bills post the difference to the Round off Expense /
Round off Income accounts (Odoo's own cash rounding, "Add a rounding line"). Bills made from a
purchase order, and vendor bills / refunds entered by hand, get it by default. Each order keeps
its own Round Off (Other Information tab).

Purchase prices include GST (the store's purchase GST taxes are "Included in Price"):

* A new order line starts at the product's cost plus GST. hn_utility starts it at the cost
  before GST, which the included tax then took 5 % off again.
* Unit Cost turns red only when the price before GST is above the product's cost. It used to
  compare the price including GST with the cost before it, so every line was red.

New products keep the GST that was chosen on them. hn_utility adds the store's Default Sales and
Purchase Tax to every new product, so a product saved with 18 % GST also carried the store's 5 %
GST and was taxed twice. The default is now added only when no tax of that store was chosen.

Cancel and Reset to Draft after a receipt:

* Cancel works once every product received has been returned to the vendor (Received is 0 on
  every line) and the bills are cancelled. Odoo refused any order with a done receipt. The done
  receipt and the return stay as stock history. If goods are still counted as received, the
  message names each product and quantity.
* Reset to Draft (confirmed orders, purchase administrators), when the bills are cancelled:
  receipts still waiting are cancelled; goods already received stay on the order, so confirming it
  again makes a receipt only for the rest, and the bill charges what was received.
* A line with goods received cannot be deleted or given another product.
    """,
    'author': 'Yogashna',
    'category': 'Inventory/Purchase',
    'version': '18.0.1.2.0',
    'license': 'LGPL-3',
    'depends': [
        'purchase',
        # receipts: Cancel after a full return, Reset to Draft.
        'purchase_stock',
        'account',
        # owns cr_onchange_packaging_price (default line price) and is_above_cost.
        'hn_utility',
        # owns product_cost ("Current Unit Cost") that is_above_cost compares with.
        'cr_last_purchase_price',
    ],
    'data': [
        'data/cash_rounding.xml',
        'views/res_config_settings_views.xml',
        'views/purchase_order_views.xml',
        'report/purchase_order_report.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'umaswadam_purchase/static/src/tax_totals.xml',
        ],
    },
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
    'auto_install': False,
}
