# -*- coding: utf-8 -*-
{
    "name": "POS Product Master (Back Office Page)",
    "version": "18.0.1.0.0",
    "summary": "Card-based Product Master page for the POS back office.",
    "description": """
Product Master
==============

Replaces the plain ``product.template`` form behind *Product Master > Products*
with a card-based back-office page (header, KPI ribbon, section cards and
slide-in editor drawers).

Design constraints
------------------

* **No new fields.** This module adds nothing to ``product.template``,
  ``product.packaging`` or ``product.barcode``. Every value shown or edited is
  a field that already exists on this database.

* **No new field logic.** The page is built on Odoo's own
  ``RelationalModel``/``Record`` datapoints and its own ``Field`` components, so
  reads, ``onchange`` round-trips, x2many commands, ``@api.constrains`` and
  ``write()`` overrides run exactly as they do on a standard form view. The
  pricing chain in ``hn_utility`` (``list_price`` compute/inverse,
  ``cost_markup_percentage`` / ``sale_markup_percentage``), the packaging flags
  from ``cr_pos_product_package`` and the ``product.barcode`` sync in
  ``bi_multi_barcode_for_product`` are all untouched and keep firing.

* **Degrades gracefully.** The set of fields to display is intersected with
  ``fields_get()`` at runtime, so a card silently drops any field whose module
  is not installed instead of crashing the page.

The page deliberately shows only what a shop floor needs to act on: identity,
pricing, inventory, availability, packaging and barcodes. Vendors, price
history, audit stamps and the sales-history table are left to the standard
product form, reachable from the page's "Full form" button.

The only server-side addition is ``get_product_master_stats()`` - a read-only
aggregate over ``pos.order.line`` and ``purchase.order.line`` used to fill the
KPI ribbon. It stores nothing.
    """,
    "author": "Yogashna",
    "category": "Point of Sale",
    "license": "LGPL-3",
    "depends": [
        "product",
        "stock",
        "purchase",
        "sale",
        "point_of_sale",
        "web",
        "pos_normal_user",
    ],
    "data": [
        "views/product_master_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "pos_product_master/static/src/product_master/product_master.scss",
            "pos_product_master/static/src/product_master/schema.js",
            "pos_product_master/static/src/product_master/product_master.js",
            "pos_product_master/static/src/product_master/product_master.xml",
        ],
        # The same four files inside the POS: bi_pos_theme's Qwik Items picker
        # opens `ProductCreator` in a dialog so a cashier creating an item at
        # the register gets this page rather than a form view. Everything they
        # import (@web/model/**, @web/views/fields/field, @web/core/user) is
        # already in the POS bundle, and the client action registered on load
        # is simply never reached there.
        "point_of_sale._assets_pos": [
            "pos_product_master/static/src/product_master/product_master.scss",
            "pos_product_master/static/src/product_master/schema.js",
            "pos_product_master/static/src/product_master/product_master.js",
            "pos_product_master/static/src/product_master/product_master.xml",
        ],
    },
    "installable": True,
    "application": False,
}
