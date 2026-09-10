# -*- coding: utf-8 -*-
"""Read-only queries behind the Purchase Receipts page.

This file deliberately declares **no field** on any model. Everything the page
shows already exists: the three received states are
``purchase.order.receipt_status`` (computed and stored by ``purchase_stock``),
and the transfer to open is whichever of ``purchase.order.picking_ids`` is not
finished yet.

Nothing here writes. The page is a router: it finds the incoming transfer Odoo
already created for an order and opens it. It never creates one, because a
picking made by hand carries no ``purchase_line_id`` on its moves and would
therefore drop out of ``qty_received``, ``receipt_status`` and the vendor-bill
match.
"""

from odoo import api, fields, models
from odoo.exceptions import AccessError

INCOMING_CODE = "incoming"

# A transfer somebody still has to act on. ``waiting`` and ``confirmed`` are two
# different flavours of "not ready" in stock and both belong here.
OPEN_PICKING_STATES = ("draft", "waiting", "confirmed", "assigned")

# States stock's own "Late" filter looks at. ``draft`` is deliberately absent: a
# transfer nobody has confirmed yet is unstarted, not late.
LATE_PICKING_STATES = ("waiting", "confirmed", "assigned")

# An order that is actually placed. Quotations (and, with ``purchase_no_rfq``,
# the renamed draft/sent states) have nothing to receive yet.
PO_PLACED_STATES = ("purchase", "done")

# Rows per block. Generous enough that a store never scrolls past the end,
# small enough that the page cannot be used to dump the whole history.
PO_LIMIT = 80
PO_STUCK_LIMIT = 20
PO_FULL_LIMIT = 40
RECEIPT_LIMIT = 60


class PurchaseReceipts(models.AbstractModel):
    """Queries for the ``purchase_receipts.receiving`` client action.

    Abstract on purpose: the page needs no table, no record and no access rules
    of its own - it is a namespace for reads that go through the ORM as the
    current user, so record rules and access rights apply exactly as they do on
    a list view.
    """

    _name = "purchase.receipts"
    _description = "Purchase Receipts page (read-only queries)"

    # ------------------------------------------------------------------
    # Public API (called over RPC by the client action)
    # ------------------------------------------------------------------
    @api.model
    def get_receiving_config(self):
        """Feature flags the client cannot work out on its own.

        ``receipt_page`` / ``order_page`` are the two optional back-office
        pages. They are looked up by xmlid rather than imported, and are NOT
        manifest dependencies: one container serves several databases, they are
        installed on some only, and an installed module whose dependency is
        uninstalled is dropped from the registry at startup.
        """
        self._pr_check_access()
        receipt_page = self.env.ref(
            "receipt_master.action_receipt_master_page", raise_if_not_found=False
        )
        order_page = self.env.ref(
            "purchase_master.action_purchase_master_page", raise_if_not_found=False
        )
        return {
            "has_purchase": self.env.user.has_group("purchase.group_purchase_user"),
            "receipt_page_tag": receipt_page.tag if receipt_page else False,
            "order_page_tag": order_page.tag if order_page else False,
            "company_currency_id": self.env.company.currency_id.id,
        }

    @api.model
    def get_receiving_overview(self, query=""):
        """The landing screen: the two button counters and the open receipts."""
        self._pr_check_access()
        return {
            "order_count": self._pr_order_count(),
            "receipts": self._pr_open_receipts(query),
            "receipt_count": self._pr_receipt_count(),
        }

    @api.model
    def get_purchase_orders(self, query="", include_full=False):
        """Orders that still have goods to receive, newest first.

        Three searches rather than one, because the three blocks answer three
        different questions and only the first one is the common case:

        * ``pending`` / ``partial`` - what the store is here to receive.
        * ``receipt_status = False`` **with** transfers - every transfer was
          cancelled. Shown with a warning and no Receive button, because the
          fix is to look at the order, not to invent a receipt. Orders with no
          transfer at all (a service-only order) are dropped here rather than
          listed as a problem they are not.
        * ``full`` - only when the user ticks "Show fully received".
        """
        self._pr_check_access()
        if not self.env.user.has_group("purchase.group_purchase_user"):
            return {"orders": [], "has_purchase": False}

        base = self._pr_order_domain(query)
        labels = self._pr_picking_state_labels()

        try:
            orders = self.env["purchase.order"].search(
                base + [("receipt_status", "in", ["pending", "partial"])],
                order="date_order desc, id desc",
                limit=PO_LIMIT,
            )
            stuck = self.env["purchase.order"].search(
                base + [("receipt_status", "=", False)],
                order="date_order desc, id desc",
                limit=PO_STUCK_LIMIT,
            )
            # No transfer at all is not a receiving problem - it is an order
            # with nothing storable on it.
            stuck = stuck.filtered(lambda order: order.picking_ids)
            full = self.env["purchase.order"]
            if include_full:
                full = self.env["purchase.order"].search(
                    base + [("receipt_status", "=", "full")],
                    order="date_order desc, id desc",
                    limit=PO_FULL_LIMIT,
                )
        except AccessError:
            return {"orders": [], "has_purchase": False}

        rows = [self._pr_order_row(order, labels) for order in orders + stuck + full]
        return {"orders": rows, "has_purchase": True}

    # ------------------------------------------------------------------
    # Purchase orders
    # ------------------------------------------------------------------
    @api.model
    def _pr_order_domain(self, query=""):
        domain = [
            ("state", "in", list(PO_PLACED_STATES)),
            ("company_id", "in", self.env.companies.ids),
        ]
        query = (query or "").strip()
        if query:
            domain += ["|", ("name", "ilike", query), ("partner_id", "ilike", query)]
        return domain

    @api.model
    def _pr_order_count(self):
        """How many orders the Receive-against-a-PO button is offering."""
        if not self.env.user.has_group("purchase.group_purchase_user"):
            return 0
        try:
            return self.env["purchase.order"].search_count(
                self._pr_order_domain() + [("receipt_status", "in", ["pending", "partial"])]
            )
        except AccessError:
            return 0

    def _pr_order_row(self, order, labels):
        """One row of the order picker.

        ``open`` is what the Receive button acts on. When there is exactly one
        the button opens it directly; when a delivery was split across
        warehouses there is more than one and the row expands into a chooser.
        """
        pickings = order.picking_ids
        open_pickings = pickings.filtered(lambda p: p.state in OPEN_PICKING_STATES)
        return {
            "id": order.id,
            "name": order.name,
            "partner_name": order.partner_id.display_name or "",
            "date_order": fields.Datetime.to_string(order.date_order),
            "amount_total": order.amount_total,
            "currency_id": order.currency_id.id,
            "receipt_status": order.receipt_status or "none",
            "open": [self._pr_picking_brief(p, labels) for p in open_pickings.sorted("id")],
            "done_count": len(pickings.filtered(lambda p: p.state == "done")),
            "cancelled_count": len(pickings.filtered(lambda p: p.state == "cancel")),
        }

    # ------------------------------------------------------------------
    # Incoming transfers
    # ------------------------------------------------------------------
    @api.model
    def _pr_receipt_domain(self, query=""):
        domain = [
            ("picking_type_code", "=", INCOMING_CODE),
            ("company_id", "in", self.env.companies.ids),
            ("state", "in", list(OPEN_PICKING_STATES)),
        ]
        query = (query or "").strip()
        if query:
            domain += [
                "|",
                "|",
                ("name", "ilike", query),
                ("origin", "ilike", query),
                ("partner_id", "ilike", query),
            ]
        return domain

    @api.model
    def _pr_receipt_count(self):
        try:
            return self.env["stock.picking"].search_count(self._pr_receipt_domain())
        except AccessError:
            return 0

    @api.model
    def _pr_open_receipts(self, query=""):
        """Incoming transfers still to be done, most urgent first."""
        labels = self._pr_picking_state_labels()
        try:
            pickings = self.env["stock.picking"].search(
                self._pr_receipt_domain(query),
                order="scheduled_date asc, id asc",
                limit=RECEIPT_LIMIT,
            )
        except AccessError:
            return []
        return [self._pr_picking_brief(picking, labels, full=True) for picking in pickings]

    def _pr_picking_brief(self, picking, labels, full=False):
        """Compact row for a transfer.

        ``is_backorder`` is the whole of the "receive again" story: the
        remainder of a part-delivered order is a backorder of the first
        transfer, and saying so on the row is what stops somebody creating a
        second receipt by hand.
        """
        brief = {
            "id": picking.id,
            "name": picking.name,
            "state": picking.state,
            "state_label": labels.get(picking.state, picking.state),
            "scheduled_date": fields.Datetime.to_string(picking.scheduled_date),
            "is_backorder": bool(picking.backorder_id),
            "backorder_of": picking.backorder_id.name or "",
            "is_late": self._pr_is_late(picking),
        }
        if full:
            brief.update(
                {
                    "partner_name": picking.partner_id.display_name or "",
                    "origin": picking.origin or "",
                    "line_count": len(picking.move_ids_without_package),
                }
            )
        return brief

    @api.model
    def _pr_is_late(self, picking):
        """Same test stock's own "Late" filter makes, against the start of today."""
        if picking.state not in LATE_PICKING_STATES:
            return False
        today = fields.Datetime.to_datetime(fields.Date.context_today(self))
        if "has_deadline_issue" in picking._fields and picking.has_deadline_issue:
            return True
        deadline = picking.date_deadline if "date_deadline" in picking._fields else False
        return bool(
            (deadline and deadline < today)
            or (picking.scheduled_date and picking.scheduled_date < today)
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @api.model
    def _pr_picking_state_labels(self):
        return dict(
            self.env["stock.picking"].fields_get(["state"])["state"]["selection"]
        )

    @api.model
    def _pr_check_access(self):
        """This page is for internal users.

        The methods above live on an ``AbstractModel``, and ``call_kw`` does no
        implicit access check on one - there is no ``ir.model.access`` row to
        fail against. The reads themselves still go through the ORM as the
        current user, so record rules apply; this only keeps a portal or public
        session out of the endpoint entirely.
        """
        if not self.env.user._is_internal():
            raise AccessError(
                self.env._("Only internal users can open the Purchase Receipts page.")
            )
