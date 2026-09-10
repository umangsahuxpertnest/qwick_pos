# -*- coding: utf-8 -*-
{
    "name": "POS Quick Product Create",
    "version": "18.0.1.0.0",
    "summary": "Reworked Create Product dialog for the POS session screen.",
    "description": """
POS Quick Product Create
========================

Replaces the form behind *POS session > burger menu > Create Product* (and
behind the "product not found, create it?" prompt raised by a scan) with a
two-column dialog:

* the single **Barcode** input is gone - barcodes are entered in a
  **Barcodes** list, the same ``product.barcode`` rows the Product Master page
  edits, so one product can carry as many scannable codes as it needs;
* a **Pack Sizes** list creates ``product.packaging`` rows (pack name, pack
  size, pack price, show-in-POS) straight from the dialog;
* **Website Category** and **Color** are dropped - neither means anything to a
  cashier standing at the till.

The dialog is a standalone view rather than an inherit of
``product.product_product_view_form_normalized``: that view is shared with the
website's own "New Product" dialog, so removing fields there would have changed
the website flow too.
    """,
    "author": "Yogashna",
    "category": "Point of Sale",
    "license": "LGPL-3",
    "depends": [
        "point_of_sale",
        "account",
        "stock",
        "bi_multi_barcode_for_product",
        "bi_multi_barcode_for_pos",
        "cr_pos_product_package",
    ],
    "data": [
        "views/pos_quick_product_views.xml",
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "pos_quick_product/static/src/pos_quick_product.js",
            "pos_quick_product/static/src/pos_quick_product.scss",
        ],
    },
    "installable": True,
    "application": False,
}
