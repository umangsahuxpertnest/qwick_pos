# -*- coding: utf-8 -*-
{
    "name": "Receipt Master (Back Office Page)",
    "version": "18.0.1.0.0",
    "summary": "Enterprise-style incoming receipt board and receipt page for the back office.",
    "description": """
Receipt Master
==============

Replaces the plain ``stock.picking`` list/form behind *Inventory > Operations >
Receipts* (and behind the **Receipts** cards of the Inventory Overview) with a
two-screen back-office page: a receipt **board** (search, status chips, KPI
ribbon) and a **receipt page** (header, status rail, KPI strip, inline-editable
operations grid, section cards and slide-in editor drawers).

Same design language as ``pos_product_master`` and ``purchase_master``, so the
three back-office pages read as one system.

Design constraints
------------------

* **No new fields.** This module adds nothing to ``stock.picking`` or
  ``stock.move``. Every value shown or edited is a field that already exists on
  this database - including ``product_cost`` / ``updated_price``, which come
  from ``cr_last_purchase_price`` and are simply displayed when installed.

* **No new field logic.** The page is built on Odoo's own
  ``RelationalModel``/``Record`` datapoints and its own ``Field`` components, so
  reads, ``onchange`` round-trips, x2many commands, ``@api.constrains`` and
  ``write()`` overrides run exactly as they do on a standard form view. The
  ``button_validate`` override in ``cr_last_purchase_price`` (which pushes the
  purchase price onto the product) keeps firing untouched, because Validate is
  the stock method called over RPC.

* **Workflow stays server-side.** Mark as Todo, Check Availability, Validate,
  Cancel, Unreserve, Lock / Unlock, Split, Put in Pack, Scrap, Print and Return
  all call the very same ``stock.picking`` methods and actions the standard
  header buttons call, in the same states and with the same contexts.

* **Degrades gracefully.** The set of fields to display is intersected with
  ``fields_get()`` at runtime, so a card or a grid column silently drops any
  field whose module is not installed instead of crashing the page.

The only server-side additions are ``get_receipt_master_config()``,
``get_receipt_master_board()`` and ``get_receipt_master_stats()`` - read-only
aggregates used to fill the KPI ribbons, the vendor history and the
backorder / return lists. They store nothing.
    """,
    "author": "Yogashna",
    "category": "Inventory/Inventory",
    "license": "LGPL-3",
    "depends": [
        "stock",
        "product",
        "web",
    ],
    "data": [
        "views/receipt_master_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "receipt_master/static/src/receipt_master/receipt_master.scss",
            "receipt_master/static/src/receipt_master/schema.js",
            "receipt_master/static/src/receipt_master/receipt_master.js",
            "receipt_master/static/src/receipt_master/receipt_master.xml",
        ],
    },
    "installable": True,
    "application": False,
}
