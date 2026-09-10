# -*- coding: utf-8 -*-
"""Read-only reporting helpers for the Receipt Master client action.

This file deliberately declares **no fields**. Everything the page needs beyond
plain fields is exposed as a method that only reads, so the compute graph stock
builds around ``stock.picking`` / ``stock.move`` - and the ``button_validate``
override ``cr_last_purchase_price`` hangs off it - keeps exactly the shape it
has today.
"""

from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError

INCOMING_CODE = "incoming"

# Everything that is not finished yet. ``waiting`` and ``confirmed`` are two
# different flavours of "not ready" in stock and both belong here.
OPEN_STATES = ("draft", "waiting", "confirmed", "assigned")

# States stock's own "Late" search filter looks at. ``draft`` is deliberately
# absent: a receipt nobody has confirmed yet is not late, it is unstarted - and
# without this a brand new draft would flag itself late the second its default
# scheduled date slipped into the past.
LATE_STATES = ("waiting", "confirmed", "assigned")

# How far back the vendor history panel reaches.
VENDOR_HISTORY_DAYS = 365

# Plenty for one receipt; keeps a runaway backorder/return chain off the page.
RELATED_LIMIT = 20

# The ``_get_action`` xmlids that resolve to a *stock.picking* list. Only these
# are swapped for the Receipt Master page - notably NOT
# ``stock.action_get_picking_type_ready_moves``, which is a stock.move list and
# would break if it were handed a picking client action.
PICKING_LIST_ACTIONS = (
    "stock.action_picking_tree_ready",
    "stock.action_picking_tree_waiting",
    "stock.action_picking_tree_late",
    "stock.action_picking_tree_backorder",
    "stock.stock_picking_action_picking_type",
)

# Which board chip each of those lands on, so a click on "Late" in the Inventory
# Overview opens the board already filtered the way the card promised.
ACTION_FILTERS = {
    "stock.action_picking_tree_ready": "assigned",
    "stock.action_picking_tree_waiting": "waiting",
    "stock.action_picking_tree_late": "late",
    "stock.action_picking_tree_backorder": "backorder",
}


class StockPickingType(models.Model):
    _inherit = "stock.picking.type"

    def _get_action(self, action_xmlid):
        """Send the Inventory Overview's *incoming* cards to the new page.

        Only the five picking-list actions above are redirected, and only for a
        single incoming operation type: everything else - outgoing, internal,
        the move-analysis action, a multi-record call - falls straight through
        to stock's own behaviour. ``receipt_master_classic`` in the context is
        the escape hatch back to the standard list.
        """
        action = super()._get_action(action_xmlid)
        if (
            self.env.context.get("receipt_master_classic")
            or action_xmlid not in PICKING_LIST_ACTIONS
            or len(self) != 1
            or self.code != INCOMING_CODE
        ):
            return action

        page = self.env.ref(
            "receipt_master.action_receipt_master_page", raise_if_not_found=False
        )
        if not page:
            return action

        return {
            "type": "ir.actions.client",
            "tag": page.tag,
            "name": action.get("display_name") or action.get("name") or page.name,
            "params": {},
            # ``_get_action`` has already put `default_picking_type_id` in
            # there, which is what narrows the board to this operation type.
            "context": dict(
                action.get("context") or {},
                receipt_master_filter=ACTION_FILTERS.get(action_xmlid, "all"),
            ),
        }


class StockPicking(models.Model):
    _inherit = "stock.picking"

    # ------------------------------------------------------------------
    # Page configuration
    # ------------------------------------------------------------------
    @api.model
    def get_receipt_master_config(self):
        """Feature flags the client cannot work out on its own.

        Everything here is either a group membership or "does this optional
        module exist", so the page can hide a column or a button instead of
        calling a method that is not installed.
        """
        picking = self.env["stock.picking"]
        move = self.env["stock.move"]

        def xmlid(name):
            record = self.env.ref(name, raise_if_not_found=False)
            return name if record else False

        return {
            "is_manager": self.env.user.has_group("stock.group_stock_manager"),
            "has_uom": self.env.user.has_group("uom.group_uom"),
            "has_packaging": self.env.user.has_group("product.group_stock_packaging"),
            "has_lots": self.env.user.has_group("stock.group_production_lot"),
            "has_multi_locations": self.env.user.has_group("stock.group_stock_multi_locations"),
            "has_owner": self.env.user.has_group("stock.group_tracking_owner"),
            "has_packages": self.env.user.has_group("stock.group_tracking_lot"),
            "has_reception_report": self.env.user.has_group("stock.group_reception_report"),
            # cr_last_purchase_price / stock_last_purchase_price
            "has_product_cost": "product_cost" in move._fields,
            "has_updated_price": "updated_price" in move._fields,
            # stock, but keep the page alive if a build ever drops them
            "can_split": hasattr(picking, "action_split_transfer"),
            "can_lock": hasattr(picking, "action_toggle_is_locked"),
            "return_action": xmlid("stock.act_stock_return_picking"),
            "delivery_report": xmlid("stock.action_report_delivery"),
            "company_currency_id": self.env.company.currency_id.id,
        }

    def get_receipt_master_barcodes(self):
        """Barcode -> scan hint for the products already on this receipt.

        Read-only, and built per receipt rather than over the whole catalog: a
        receiving clerk only ever scans what is on the pallet in front of them,
        so the map stays small enough for the browser to resolve a scan with no
        round trip - and, more to the point, with no barcode *nomenclature* in
        the way. Nomenclature prefixes are what silently swallow scans on the
        POS side; receiving compares the printed digits exactly instead.

        Each entry carries the quantity one scan stands for, so scanning the
        case barcode on a carton books the whole case while scanning the bottle
        books one unit.
        """
        self.ensure_one()
        products = self.move_ids_without_package.product_id
        if not products:
            return {}

        entries = {}

        def add(code, product, qty, kind):
            code = (code or "").strip()
            if not code or qty <= 0:
                return
            # First writer wins, and units are registered first: a bottle
            # barcode must never be shadowed by a packaging that happens to
            # reuse the same digits.
            entries.setdefault(
                code,
                {
                    "product_id": product.id,
                    "name": product.display_name,
                    "qty": qty,
                    "kind": kind,
                },
            )

        for product in products:
            add(product.barcode, product, 1, "unit")

        packagings = self.env["product.packaging"].search(
            [("product_id", "in", products.ids), ("barcode", "!=", False)]
        )
        for packaging in packagings:
            add(packaging.barcode, packaging.product_id, packaging.qty or 1, "pack")

        # bi_multi_barcode_for_product hangs extra barcodes off the template,
        # optionally pointing at a packaging - which is how a second case code
        # for the same product gets its quantity.
        # Guarded on its own: this model is optional, and a stock user with no
        # record rule for it would otherwise cost the whole map rather than
        # just the extra codes.
        if "product.barcode" in self.env:
            try:
                by_template = {}
                for product in products:
                    by_template.setdefault(product.product_tmpl_id.id, product)
                extra = self.env["product.barcode"].search(
                    [("product_tmpl_id", "in", list(by_template))]
                )
                for line in extra:
                    product = by_template.get(line.product_tmpl_id.id)
                    if not product:
                        continue
                    packaging = line.packaging_id if "packaging_id" in line._fields else False
                    if packaging:
                        add(line.barcode, product, packaging.qty or 1, "pack")
                    else:
                        add(line.barcode, product, 1, "unit")
            except AccessError:
                pass

        return entries

    # ------------------------------------------------------------------
    # Board (receipt list screen)
    # ------------------------------------------------------------------
    @api.model
    def _rmx_base_domain(self, picking_type_id=None):
        """Incoming transfers of the companies the user is looking at."""
        domain = [
            ("picking_type_code", "=", INCOMING_CODE),
            ("company_id", "in", self.env.companies.ids),
        ]
        if picking_type_id:
            domain.append(("picking_type_id", "=", picking_type_id))
        return domain

    @api.model
    def _rmx_late_domain(self):
        """Transcription of stock's own "Late" search filter.

        Same states, same three-way test (deadline issue / deadline passed /
        schedule passed) and the same comparison against the *start of today*
        rather than the current instant, so this page and the standard list
        agree on which receipts are late.

        Returned to the client as well as used for the counter, so the number on
        the "Late" chip always matches the rows behind it. The datetime is
        pre-serialised because this domain makes a JSON round trip.
        """
        today = fields.Datetime.to_string(
            fields.Datetime.to_datetime(fields.Date.context_today(self))
        )
        domain = [("state", "in", list(LATE_STATES))]
        if "has_deadline_issue" in self._fields:
            domain += [
                "|",
                "|",
                ("has_deadline_issue", "=", True),
                ("date_deadline", "<", today),
                ("scheduled_date", "<", today),
            ]
        else:
            domain += ["|", ("date_deadline", "<", today), ("scheduled_date", "<", today)]
        return domain

    @api.model
    def get_receipt_master_board(self, picking_type_id=None):
        """Counters for the board KPI ribbon and the status chips."""
        picking = self.env["stock.picking"]
        base_domain = self._rmx_base_domain(picking_type_id)

        counts = {}
        for row in picking._read_group(base_domain, groupby=["state"], aggregates=["__count"]):
            counts[row[0]] = row[1]

        board = {
            "counts": counts,
            "todo_count": sum(counts.get(state, 0) for state in OPEN_STATES),
            "ready_count": counts.get("assigned", 0),
            "draft_count": counts.get("draft", 0),
            "late_count": picking.search_count(base_domain + self._rmx_late_domain()),
            "late_domain": self._rmx_late_domain(),
            "backorder_count": picking.search_count(
                base_domain + [("backorder_id", "!=", False), ("state", "in", list(OPEN_STATES))]
            ),
            "month": {"count": 0, "units": 0.0},
        }

        month_start = fields.Datetime.to_datetime(
            fields.Date.context_today(self).replace(day=1)
        )
        board["month"]["count"] = picking.search_count(
            base_domain + [("state", "=", "done"), ("date_done", ">=", month_start)]
        )
        board["month"]["units"] = self._rmx_month_units(month_start, picking_type_id)
        return board

    @api.model
    def _rmx_month_units(self, month_start, picking_type_id=None):
        """Units actually received this month, straight off the moves."""
        domain = [
            ("picking_id.picking_type_id.code", "=", INCOMING_CODE),
            ("company_id", "in", self.env.companies.ids),
            ("state", "=", "done"),
            ("date", ">=", month_start),
        ]
        if picking_type_id:
            domain.append(("picking_id.picking_type_id", "=", picking_type_id))
        try:
            rows = self.env["stock.move"]._read_group(domain, aggregates=["quantity:sum"])
        except AccessError:
            return 0.0
        return round((rows[0][0] or 0.0) if rows else 0.0, 2)

    # ------------------------------------------------------------------
    # Receipt page
    # ------------------------------------------------------------------
    def get_receipt_master_stats(self):
        """Source document, vendor history and the backorder / return chain.

        Pure read: it writes nothing and adds no field to the model. Each block
        is guarded on its own, so a user without purchase or scrap access simply
        gets an empty entry instead of an error page.

        Line-level figures (demand, received, receipt value, duplicate
        products) are deliberately **not** here - the client computes them off
        the datapoints it already holds, so they stay live while you type
        instead of freezing until the next save.

        :return: dict - see the literal below for the shape.
        """
        self.ensure_one()

        return {
            "company_currency_id": (
                self.company_id.currency_id.id or self.env.company.currency_id.id
            ),
            "purchase": self._rmx_purchase(),
            "vendor": self._rmx_vendor_figures(),
            "backorder_of": self._rmx_picking_brief(self.backorder_id),
            "backorders": self._rmx_picking_list(self.backorder_ids),
            "returns": self._rmx_returns(),
            "scrap_count": self._rmx_scrap_count(),
        }

    def _rmx_purchase(self):
        """The purchase order this receipt was raised from, when there is one."""
        if "purchase_id" not in self._fields:
            return None
        try:
            order = self.purchase_id
        except AccessError:
            return None
        if not order:
            return None
        return {
            "id": order.id,
            "name": order.name,
            "state": order.state,
            "amount_total": order.amount_total,
            "currency_id": order.currency_id.id,
            # ``fields.Datetime.to_string`` and not ``isoformat()``: the client
            # deserialises with luxon's ``fromSQL``, which rejects the "T"
            # separator an ISO string carries.
            "date_order": fields.Datetime.to_string(order.date_order),
        }

    def _rmx_vendor_figures(self):
        """Receipts from the same partner over the last year, this one aside."""
        figures = {"done": 0, "open": 0, "last": None}
        if not self.partner_id:
            return figures

        picking = self.env["stock.picking"]
        since = fields.Datetime.now() - timedelta(days=VENDOR_HISTORY_DAYS)
        domain = [
            ("picking_type_code", "=", INCOMING_CODE),
            ("partner_id", "=", self.partner_id.id),
            ("company_id", "in", self.env.companies.ids),
        ]
        if self.id:
            domain.append(("id", "!=", self.id))

        figures["done"] = picking.search_count(
            domain + [("state", "=", "done"), ("date_done", ">=", since)]
        )
        figures["open"] = picking.search_count(domain + [("state", "in", list(OPEN_STATES))])

        last = picking.search(
            domain + [("state", "=", "done")], order="date_done desc, id desc", limit=1
        )
        if last:
            figures["last"] = {
                "id": last.id,
                "name": last.name,
                "date": fields.Datetime.to_string(last.date_done),
                "origin": last.origin or "",
            }
        return figures

    def _rmx_returns(self):
        """Return transfers raised against this receipt."""
        if "return_ids" not in self._fields:
            return []
        try:
            return self._rmx_picking_list(self.return_ids)
        except AccessError:
            return []

    def _rmx_scrap_count(self):
        if "stock.scrap" not in self.env:
            return 0
        try:
            return self.env["stock.scrap"].search_count([("picking_id", "=", self.id)])
        except AccessError:
            return 0

    def _rmx_picking_list(self, pickings):
        """Compact rows for a related-transfer panel, oldest first."""
        try:
            ordered = pickings.sorted("id")
        except AccessError:
            return []
        labels = self._rmx_state_labels()
        return [
            self._rmx_picking_brief(picking, labels) for picking in ordered[:RELATED_LIMIT]
        ]

    def _rmx_state_labels(self):
        return dict(self.env["stock.picking"].fields_get(["state"])["state"]["selection"])

    def _rmx_picking_brief(self, picking, labels=None):
        if not picking:
            return None
        labels = labels if labels is not None else self._rmx_state_labels()
        return {
            "id": picking.id,
            "name": picking.name,
            "state": picking.state,
            "state_label": labels.get(picking.state, picking.state),
            "scheduled_date": fields.Datetime.to_string(picking.scheduled_date),
            "date_done": fields.Datetime.to_string(picking.date_done),
        }

    # NOTE: no workflow is re-implemented here. Mark as Todo / Check
    # Availability / Validate / Cancel / Unreserve / Lock / Unlock / Split /
    # Put in Pack / Scrap / Print / Return are the stock ``stock.picking``
    # methods and actions, called over RPC by the page with the same contexts
    # the standard header uses.
