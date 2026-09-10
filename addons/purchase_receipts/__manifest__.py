# -*- coding: utf-8 -*-
{
    "name": "Purchase Receipts (Receiving Page)",
    "version": "18.0.1.0.0",
    "summary": "One door into receiving: receive against a purchase order, or without one.",
    "description": """
Purchase Receipts
=================

Adds a **Purchase Receipts** application - its own root menu, one page - that
gives the store a single, obvious place to start receiving goods:

* **Receive against a Purchase Order** (the main path) - a picker of confirmed
  orders that still have something to receive. An order that was only part
  delivered stays in the list as *Partially Received*, so "receive the rest of
  it later" needs no new concept: it is the same button again.
* **Receive without a Purchase Order** (the secondary path) - a blank incoming
  transfer, for goods that arrive with no order behind them.

Design constraints
------------------

* **No new fields.** This module adds nothing to ``purchase.order``,
  ``stock.picking`` or any other model. Every value on the page already exists
  in the database - the three received states come from
  ``purchase.order.receipt_status``, which ``purchase_stock`` already computes
  and stores.

* **It never creates a transfer for a purchase order.** For a PO the page is
  strictly a router: it opens the incoming transfer Odoo itself created when
  the order was confirmed. A hand-made picking would carry no
  ``purchase_line_id`` on its moves, and would therefore never count towards
  ``qty_received``, would leave ``receipt_status`` stuck, would break the
  vendor-bill match and would skip the cost update in
  ``cr_last_purchase_price``. Creating a transfer is offered only on the
  "no PO" path, where there is nothing to link to.

* **No workflow of its own.** Receiving, validating and the backorder dialog
  are the standard ``stock.picking`` screens and methods, reached from here
  exactly as they are reached from *Inventory > Operations > Receipts*.

* **Degrades gracefully.** When ``receipt_master`` / ``purchase_master`` are
  installed the page opens their back-office screens; when they are not, it
  opens the standard Odoo form. Neither is a manifest dependency, because one
  container serves several databases and they are not installed on all of them.

The only server-side additions are ``get_receiving_config()``,
``get_receiving_overview()`` and ``get_purchase_orders()`` - read-only queries
that store nothing and run no cron.
    """,
    "author": "Yogashna",
    "category": "Inventory/Purchase",
    "license": "LGPL-3",
    "depends": [
        # `purchase_stock` and not just `purchase`: `receipt_status`,
        # `picking_ids` and the PO -> incoming transfer link are all defined
        # there, and this page is meaningless without them.
        "purchase_stock",
        "stock",
        "web",
    ],
    "data": [
        "views/purchase_receipts_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "purchase_receipts/static/src/purchase_receipts/purchase_receipts.scss",
            "purchase_receipts/static/src/purchase_receipts/purchase_receipts.js",
            "purchase_receipts/static/src/purchase_receipts/purchase_receipts.xml",
        ],
    },
    "installable": True,
    "application": True,
}
