# -*- coding: utf-8 -*-
{
    'name': 'UmaPrasad Product Stickers',
    'summary': 'Print the 90 x 65 mm product sticker (nutrition, ingredients, MRP, USP, dates, barcode) '
               'from the product, the purchase order and the receipt.',
    'description': """
UmaPrasad product stickers (client design "UMA PRASAD - LABEL", 90 x 65 mm, one sticker per page
for a label printer).

Product (Sticker tab on the product form):

- Ingredients, vegetarian mark, net quantity (g, kg, ml or L), shelf life (days or months),
  an optional fixed MRP, and the nutrition table per 100 g with its % column and the
  vitamin and mineral line. Values are typed as they should print.

Printing (a "Print Stickers" window, then a PDF):

- From the product form or the product list (Action > Print Stickers), the Product Master page,
  the purchase order (form and Purchase Order page) and the receipt (form and Receipts page).
- One row per product: number of stickers (ordered or received quantity by default),
  Mfg. Date (today, or the receipt's date), Exp. Date (Mfg. Date + shelf life), Batch No., MRP.
  All can be changed before printing.
- MRP = the product's fixed MRP, or its sales price with its sales taxes.
- USP (unit sale price) = MRP per g (per ml) under 1 kg (1 L), per kg (per L) from 1 kg up.
- Barcode = the product's barcode (EAN-13, EAN-8, UPC-A when valid, otherwise Code 128);
  empty when the product has none.

Company texts on the sticker (brand line, address, phone, email, FSSAI licence number,
manufacturer) are on the company form, Product Stickers tab.

Buttons on the Product Master, Purchase Order and Receipts pages are template extensions:
they apply only where those pages are installed.
    """,
    'author': 'Yogashna',
    'category': 'Inventory/Inventory',
    'version': '18.0.1.0.0',
    'license': 'LGPL-3',
    'depends': ['product', 'purchase_stock'],
    'data': [
        'security/ir.model.access.csv',
        'report/sticker_report.xml',
        'wizard/sticker_wizard_views.xml',
        'views/product_views.xml',
        'views/purchase_stock_views.xml',
        'views/res_company_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'umaswadam_product_label/static/src/sticker_buttons.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
