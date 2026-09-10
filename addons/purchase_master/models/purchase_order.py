# -*- coding: utf-8 -*-
"""Read-only reporting helpers for the Purchase Master client action.

This file deliberately declares **no fields**. Everything the page needs beyond
plain fields is exposed as a method that only reads, so the compute graph that
``hn_utility`` and ``cr_last_purchase_price`` build around
``purchase.order.line`` keeps exactly the shape it has today.
"""

from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError

# Order states that count as a committed purchase.
CONFIRMED_STATES = ("purchase", "done")

# Order states the board treats as "not finalised yet".
OPEN_STATES = ("draft", "sent", "to approve", "purchase")

# Every state a delivery can still be expected in. ``done`` belongs here: with
# "Lock Confirmed Orders" on - which is how this database is configured -
# ``button_confirm`` runs straight into ``button_done``, so a locked order is
# the *normal* state for goods that have not arrived yet. Filtering the receipt
# and late counters on ``purchase`` alone would report zero forever.
AWAITING_STATES = ("draft", "sent", "to approve", "purchase", "done")

# How far back the vendor history panel reaches.
VENDOR_HISTORY_DAYS = 365

# Plenty for one order; keeps a runaway receipt/bill count off the page.
RELATED_LIMIT = 20


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    # ------------------------------------------------------------------
    # Page configuration
    # ------------------------------------------------------------------
    @api.model
    def get_purchase_master_config(self):
        """Feature flags the client cannot work out on its own.

        Everything here is either a group membership or "does this optional
        module exist", so the page can hide a column or a button instead of
        calling a method that is not installed.
        """
        order = self.env["purchase.order"]
        line = self.env["purchase.order.line"]
        quick_action = self.env.ref(
            "pos_normal_user.action_purchase_quick_product_wizard", raise_if_not_found=False
        )
        # receipt_master replaces the stock.picking form with its own page. It
        # is not a dependency of this module, so the receipt list falls back to
        # the standard form when it is not installed.
        receipt_action = self.env.ref(
            "receipt_master.action_receipt_master_page", raise_if_not_found=False
        )
        return {
            "is_manager": self.env.user.has_group("purchase.group_purchase_manager"),
            "has_uom": self.env.user.has_group("uom.group_uom"),
            "has_packaging": self.env.user.has_group("product.group_stock_packaging"),
            "has_multi_currency": self.env.user.has_group("base.group_multi_currency"),
            # purchase_stock
            "has_receipts": "picking_ids" in order._fields,
            # cr_po_quick_copy
            "can_duplicate": hasattr(order, "action_duplicate"),
            # hn_utility / cr_last_purchase_price
            "has_packaging_price": "packaging_price" in line._fields,
            "has_product_cost": "product_cost" in line._fields,
            # pos_normal_user
            "quick_product_action": quick_action.id if quick_action else False,
            # receipt_master
            "receipt_page_action": receipt_action.id if receipt_action else False,
            "company_currency_id": self.env.company.currency_id.id,
        }

    # ------------------------------------------------------------------
    # Receipts
    # ------------------------------------------------------------------
    def _get_action_view_picking(self, pickings):
        """Send a single receipt to the Receipt Master page.

        Both ways of asking a purchase order for its receipts funnel through
        here: the *Receipts* smart button on the standard purchase order form,
        and the *View Receipts* entry on the Purchase Master page. Standard
        Odoo opens ``stock.view_picking_form`` when exactly one picking is
        involved; open ``receipt_master``'s page instead - the same screen
        *Inventory > Operations > Receipts* leads to - so a receipt looks the
        same wherever it is reached from.

        Left alone in three cases: ``receipt_master`` is not installed, the
        order has several receipts (the page has no equivalent of that list),
        or the picking is a return going the other way, which is not a receipt
        and has no business on the receipts page.
        """
        action = self.env.ref(
            "receipt_master.action_receipt_master_page", raise_if_not_found=False
        )
        if action and len(pickings) == 1 and pickings.picking_type_id.code == "incoming":
            result = self.env["ir.actions.actions"]._for_xml_id(
                "receipt_master.action_receipt_master_page"
            )
            # The page only trusts `active_id` when `active_model` confirms it
            # really is a stock.picking - see its `initialResId`.
            result["context"] = {
                "active_id": pickings.id,
                "active_ids": pickings.ids,
                "active_model": "stock.picking",
            }
            return result
        return super()._get_action_view_picking(pickings)

    # ------------------------------------------------------------------
    # Board (order list screen)
    # ------------------------------------------------------------------
    @api.model
    def _pmx_late_domain(self):
        """Orders whose expected arrival has passed and that are not fully in.

        Returned to the client as well as used for the counter, so the number
        on the "Late" chip always matches the rows behind it. The datetime is
        pre-serialised because this domain makes a JSON round trip.
        """
        domain = [
            ("state", "in", list(AWAITING_STATES)),
            ("date_planned", "<", fields.Datetime.to_string(fields.Datetime.now())),
        ]
        if "receipt_status" in self._fields:
            # `!=` also matches rows where the status is not set yet (draft),
            # which is what we want: nothing received means nothing arrived.
            domain.append(("receipt_status", "!=", "full"))
        return domain

    @api.model
    def get_purchase_master_board(self):
        """Counters and totals for the board KPI ribbon and the status chips.

        Amounts use ``amount_total_cc`` (the stored company-currency total), so
        a multi-currency database still sums something comparable.
        """
        order = self.env["purchase.order"]
        base_domain = [("company_id", "in", self.env.companies.ids)]
        has_amount_cc = "amount_total_cc" in order._fields
        aggregates = ["__count"] + (["amount_total_cc:sum"] if has_amount_cc else [])

        counts = {}
        amounts = {}
        for row in order._read_group(base_domain, groupby=["state"], aggregates=aggregates):
            state = row[0]
            counts[state] = row[1]
            amounts[state] = (row[2] or 0.0) if has_amount_cc else 0.0

        late_domain = base_domain + self._pmx_late_domain()

        board = {
            "counts": counts,
            "amounts": amounts,
            "open_count": sum(counts.get(state, 0) for state in OPEN_STATES),
            "open_amount": sum(amounts.get(state, 0.0) for state in OPEN_STATES),
            "late_count": order.search_count(late_domain),
            "late_domain": self._pmx_late_domain(),
            "to_bill_count": order.search_count(
                base_domain
                + [("state", "in", list(CONFIRMED_STATES)), ("invoice_status", "=", "to invoice")]
            ),
            "to_receive_count": 0,
            "month": {"count": 0, "amount": 0.0},
            "company_currency_id": self.env.company.currency_id.id,
        }

        if "receipt_status" in order._fields:
            board["to_receive_count"] = order.search_count(
                base_domain
                + [
                    ("state", "in", list(CONFIRMED_STATES)),
                    ("receipt_status", "in", ("pending", "partial")),
                ]
            )

        month_start = fields.Date.context_today(self).replace(day=1)
        month_rows = order._read_group(
            base_domain
            + [
                ("state", "in", list(CONFIRMED_STATES)),
                ("date_order", ">=", fields.Datetime.to_datetime(month_start)),
            ],
            aggregates=aggregates,
        )
        if month_rows:
            row = month_rows[0]
            board["month"] = {
                "count": row[0],
                "amount": (row[1] or 0.0) if has_amount_cc else 0.0,
            }
        return board

    # ------------------------------------------------------------------
    # Order page
    # ------------------------------------------------------------------
    def get_purchase_master_stats(self, blocks=None):
        """Vendor history, fulfilment progress, receipts and bills for one order.

        Pure read: it writes nothing and adds no field to the model. Each block
        is guarded on its own, so a user without stock or accounting access
        simply gets an empty list instead of an error page.

        :param blocks: names of the optional blocks the page actually shows
            ("vendor", "receipts", "bills"). A card switched off in the client's
            HIDDEN_CARDS list drops the queries behind it too, instead of
            paying for figures nobody sees. ``None`` means "all of them", so an
            older client keeps the previous behaviour.
        :return: dict - see the literal below for the shape.
        """
        self.ensure_one()
        wanted = None if blocks is None else set(blocks)

        stats = {
            "currency_id": self.currency_id.id,
            "company_currency_id": self.company_id.currency_id.id,
            "vendor": {
                "orders": 0,
                "amount": 0.0,
                "last_order": None,
                "on_time_rate": None,
            },
            "progress": {"ordered": 0.0, "received": 0.0, "billed": 0.0},
            "above_cost_lines": 0,
            "receipts": [],
            "bills": [],
        }

        def wants(block):
            return wanted is None or block in wanted

        if wants("vendor"):
            stats["vendor"] = self._pmx_vendor_figures()
        # Always: the KPI strip reads `progress` and the grid header reads the
        # over-cost count, and neither of those is a card.
        stats["progress"], stats["above_cost_lines"] = self._pmx_line_figures()
        if wants("receipts"):
            stats["receipts"] = self._pmx_receipts()
        if wants("bills"):
            stats["bills"] = self._pmx_bills()
        return stats

    def _pmx_vendor_figures(self):
        """Confirmed spend with this vendor over the last year, this order aside."""
        figures = {"orders": 0, "amount": 0.0, "last_order": None, "on_time_rate": None}
        if not self.partner_id:
            return figures

        # ``on_time_rate`` comes from purchase_stock and is -1 ("no data yet")
        # rather than 0 when the vendor has no receipt history.
        if "on_time_rate" in self._fields and self.on_time_rate >= 0:
            figures["on_time_rate"] = round(self.on_time_rate, 1)

        order = self.env["purchase.order"]
        since = fields.Datetime.now() - timedelta(days=VENDOR_HISTORY_DAYS)
        domain = [
            ("partner_id", "=", self.partner_id.id),
            ("state", "in", list(CONFIRMED_STATES)),
            ("date_order", ">=", since),
        ]
        if self.id:
            domain.append(("id", "!=", self.id))

        has_amount_cc = "amount_total_cc" in order._fields
        aggregates = ["__count"] + (["amount_total_cc:sum"] if has_amount_cc else [])
        rows = order._read_group(domain, aggregates=aggregates)
        if rows:
            figures["orders"] = rows[0][0]
            figures["amount"] = (rows[0][1] or 0.0) if has_amount_cc else 0.0

        last = order.search(domain, order="date_order desc", limit=1)
        if last:
            figures["last_order"] = {
                "id": last.id,
                "name": last.name,
                # ``fields.Datetime.to_string`` and not ``isoformat()``: the
                # client deserialises with luxon's ``fromSQL``, which rejects
                # the "T" separator an ISO string carries.
                "date": fields.Datetime.to_string(last.date_order),
                "amount": last.amount_total,
                "currency_id": last.currency_id.id,
            }
        return figures

    def _pmx_line_figures(self):
        """Ordered / received / billed quantities and the over-cost line count."""
        lines = self.order_line.filtered(lambda line: not line.display_type and not line.is_downpayment)
        progress = {
            "ordered": round(sum(lines.mapped("product_qty")), 2),
            "received": round(sum(lines.mapped("qty_received")), 2),
            "billed": round(sum(lines.mapped("qty_invoiced")), 2),
        }
        above_cost = 0
        # ``product_cost`` is cr_last_purchase_price's related to the product's
        # standard price; without that module there is nothing to compare to.
        if "product_cost" in self.env["purchase.order.line"]._fields:
            above_cost = len(lines.filtered(lambda line: line.price_unit > line.product_cost))
        return progress, above_cost

    def _pmx_receipts(self):
        """Incoming shipments generated by this order, oldest schedule first."""
        if "picking_ids" not in self._fields:
            return []
        try:
            pickings = self.picking_ids.sorted(lambda p: (p.scheduled_date or fields.Datetime.now(), p.id))
            labels = dict(
                self.env["stock.picking"].fields_get(["state"])["state"]["selection"]
            )
            return [
                {
                    "id": picking.id,
                    "name": picking.name,
                    "state": picking.state,
                    "state_label": labels.get(picking.state, picking.state),
                    "scheduled_date": fields.Datetime.to_string(picking.scheduled_date),
                    "date_done": fields.Datetime.to_string(picking.date_done),
                }
                for picking in pickings[:RELATED_LIMIT]
            ]
        except AccessError:
            # Buyers without stock rights still get the rest of the page.
            return []

    def _pmx_bills(self):
        """Vendor bills linked to this order."""
        try:
            moves = self.invoice_ids.sorted("id")
            state_labels = dict(
                self.env["account.move"].fields_get(["state"])["state"]["selection"]
            )
            payment_labels = dict(
                self.env["account.move"].fields_get(["payment_state"])["payment_state"]["selection"]
            )
            return [
                {
                    "id": move.id,
                    "name": move.name,
                    "state": move.state,
                    "state_label": state_labels.get(move.state, move.state),
                    "payment_state": move.payment_state,
                    "payment_label": payment_labels.get(move.payment_state, ""),
                    "invoice_date": fields.Date.to_string(move.invoice_date),
                    "amount_total": move.amount_total,
                    "currency_id": move.currency_id.id,
                }
                for move in moves[:RELATED_LIMIT]
            ]
        except AccessError:
            return []

    # NOTE: no workflow is re-implemented here. Confirm / Approve / Cancel /
    # Lock / Unlock / Set to Draft / Print / Send by Email / Create Bill /
    # View Receipts / Duplicate are the stock ``purchase.order`` methods, called
    # over RPC by the page with the same contexts the standard header uses.
