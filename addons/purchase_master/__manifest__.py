# -*- coding: utf-8 -*-
{
    "name": "Purchase Master (Back Office Page)",
    "version": "18.0.1.0.0",
    "summary": "Enterprise-style Purchase Order board and order page for the back office.",
    "description": """
Purchase Master
===============

Replaces the plain ``purchase.order`` list/form behind *Purchase > Orders >
Purchase Orders* with a two-screen back-office page: an order **board** (search,
status chips, KPI ribbon) and an **order page** (header, status rail, KPI strip,
inline-editable line grid, section cards and slide-in editor drawers).

Design constraints
------------------

* **No new fields.** This module adds nothing to ``purchase.order`` or
  ``purchase.order.line``. Every value shown or edited is a field that already
  exists on this database.

* **No new field logic.** The page is built on Odoo's own
  ``RelationalModel``/``Record`` datapoints and its own ``Field`` components, so
  reads, ``onchange`` round-trips, x2many commands, ``@api.constrains`` and
  ``write()`` overrides run exactly as they do on a standard form view. The
  packaging-price chain in ``hn_utility`` (``packaging_price`` ->
  ``price_unit``, ``markup`` / ``margin`` / ``on_hand_quantity`` /
  ``is_above_cost``), the ``product_cost`` / ``is_override_price`` pair from
  ``cr_last_purchase_price``, the renamed draft/sent states from
  ``purchase_no_rfq`` and the ``action_duplicate`` button from
  ``cr_po_quick_copy`` are all untouched and keep firing.

* **Workflow stays server-side.** Confirm, Approve, Cancel, Lock, Unlock, Set to
  Draft, Print, Send by Email, Create Bill, View Receipts and Duplicate all call
  the very same ``purchase.order`` methods the standard header buttons call, in
  the same states and with the same contexts.

* **Degrades gracefully.** The set of fields to display is intersected with
  ``fields_get()`` at runtime, so a card or a grid column silently drops any
  field whose module is not installed instead of crashing the page.

The only server-side additions are ``get_purchase_master_config()``,
``get_purchase_master_board()`` and ``get_purchase_master_stats()`` - read-only
aggregates used to fill the KPI ribbons, the vendor history and the receipt /
bill lists. They store nothing.
    """,
    "author": "Yogashna",
    "category": "Inventory/Purchase",
    "license": "LGPL-3",
    "depends": [
        "purchase",
        "product",
        "stock",
        # Not just for `picking_ids`: `_get_action_view_picking` is defined
        # here, and a module that does not depend on it loads *before* it
        # (alphabetically, at the same depth in the graph), which puts
        # purchase_stock's version last in the MRO and silently discards the
        # override below it.
        "purchase_stock",
        "web",
    ],
    "data": [
        "views/purchase_master_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "purchase_master/static/src/purchase_master/purchase_master.scss",
            "purchase_master/static/src/purchase_master/schema.js",
            "purchase_master/static/src/purchase_master/purchase_master.js",
            "purchase_master/static/src/purchase_master/purchase_master.xml",
        ],
    },
    "installable": True,
    "application": False,
}
