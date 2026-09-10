# -*- coding: utf-8 -*-
"""Read-only reporting helpers for the Product Master client action.

This file deliberately declares **no fields**. Adding a stored field here would
re-order the compute graph that ``hn_utility`` builds around ``list_price`` /
``cost_markup_percentage``, so everything the page needs beyond plain fields is
exposed as a method that only reads.
"""

from collections import defaultdict
from datetime import datetime, time, timedelta

import pytz

from odoo import api, fields, models

# POS order states that count as a realised sale.
POS_DONE_STATES = ("paid", "done", "invoiced")

# How far back the single stats query reaches. Every window below is derived
# from the rows this returns, so one round trip fills the whole page.
STATS_WINDOW_DAYS = 90

# Windows (in days, counting today as day 1) reported to the client.
STATS_BUCKETS = (1, 7, 30, 90)

_DOW_LABELS = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")


def _empty_stats():
    return {
        "buckets": {str(d): {"qty": 0.0, "amount": 0.0} for d in STATS_BUCKETS},
        "yesterday": {"qty": 0.0, "amount": 0.0},
        "today_trend": None,
        "sparkline": [],
        "top_hour": None,
        "open_po": {"orders": 0, "qty": 0.0},
        "last_sale": None,
    }


class ProductTemplate(models.Model):
    _inherit = "product.template"

    # ------------------------------------------------------------------
    # Product Master KPIs
    # ------------------------------------------------------------------
    @api.model
    def _pm_user_timezone(self):
        """Timezone used to decide what "today" means for the KPI ribbon."""
        return self.env.user.tz or "UTC"

    def get_product_master_stats(self):
        """POS velocity and open-PO figures for this template.

        Called over RPC by the Product Master client action. Pure read: it
        writes nothing and adds no field to the model.

        :return: dict - see :func:`_empty_stats` for the shape.
        """
        self.ensure_one()

        stats = _empty_stats()
        variant_ids = self.product_variant_ids.ids
        if not variant_ids:
            return stats

        tz_name = self._pm_user_timezone()
        tz = pytz.timezone(tz_name)
        today_local = pytz.utc.localize(fields.Datetime.now()).astimezone(tz).date()
        since_local = today_local - timedelta(days=STATS_WINDOW_DAYS - 1)
        since_utc = (
            tz.localize(datetime.combine(since_local, time.min))
            .astimezone(pytz.utc)
            .replace(tzinfo=None)
        )

        # One grouped query covers every window, the sparkline and the top
        # hour. Raw SQL bypasses record rules, so the company filter below is
        # what keeps a multi-company database honest.
        self.env.cr.execute(
            """
            SELECT (po.date_order AT TIME ZONE 'UTC' AT TIME ZONE %s)::date            AS day,
                   EXTRACT(HOUR FROM (po.date_order AT TIME ZONE 'UTC' AT TIME ZONE %s))::int AS hour,
                   EXTRACT(DOW  FROM (po.date_order AT TIME ZONE 'UTC' AT TIME ZONE %s))::int AS dow,
                   SUM(pol.qty)                 AS qty,
                   SUM(pol.price_subtotal_incl) AS amount
              FROM pos_order_line pol
              JOIN pos_order po ON po.id = pol.order_id
             WHERE pol.product_id = ANY(%s)
               AND po.state       = ANY(%s)
               AND po.company_id  = ANY(%s)
               AND po.date_order >= %s
          GROUP BY day, hour, dow
            """,
            (
                tz_name,
                tz_name,
                tz_name,
                variant_ids,
                list(POS_DONE_STATES),
                self.env.companies.ids,
                since_utc,
            ),
        )
        rows = self.env.cr.dictfetchall()

        buckets = {d: {"qty": 0.0, "amount": 0.0} for d in STATS_BUCKETS}
        yesterday = {"qty": 0.0, "amount": 0.0}
        amount_by_day = defaultdict(float)
        qty_by_slot = defaultdict(float)
        last_sale_day = None

        yesterday_local = today_local - timedelta(days=1)

        for row in rows:
            qty = float(row["qty"] or 0.0)
            amount = float(row["amount"] or 0.0)
            day = row["day"]

            delta = (today_local - day).days
            for window in STATS_BUCKETS:
                if 0 <= delta < window:
                    buckets[window]["qty"] += qty
                    buckets[window]["amount"] += amount

            if day == yesterday_local:
                yesterday["qty"] += qty
                yesterday["amount"] += amount

            amount_by_day[day] += amount
            qty_by_slot[(row["dow"], row["hour"])] += qty

            if last_sale_day is None or day > last_sale_day:
                last_sale_day = day

        stats["buckets"] = {
            str(window): {
                "qty": round(values["qty"], 2),
                "amount": round(values["amount"], 2),
            }
            for window, values in buckets.items()
        }
        stats["yesterday"] = {
            "qty": round(yesterday["qty"], 2),
            "amount": round(yesterday["amount"], 2),
        }

        # Percentage swing of today's takings against yesterday's. None when
        # yesterday sold nothing - a "+100%" against a zero base reads as
        # signal when it is noise.
        if yesterday["amount"]:
            today_amount = buckets[1]["amount"]
            stats["today_trend"] = round(
                (today_amount - yesterday["amount"]) / yesterday["amount"] * 100.0, 1
            )

        # Seven bars, oldest first, so the client can render them as-is.
        stats["sparkline"] = [
            {
                "day": (today_local - timedelta(days=offset)).isoformat(),
                "amount": round(amount_by_day.get(today_local - timedelta(days=offset), 0.0), 2),
            }
            for offset in range(6, -1, -1)
        ]

        if qty_by_slot:
            (dow, hour), qty = max(qty_by_slot.items(), key=lambda item: item[1])
            stats["top_hour"] = {
                "label": "%s %s" % (_DOW_LABELS[dow % 7], self._pm_format_hour_range(hour)),
                "qty": round(qty, 2),
            }

        if last_sale_day is not None:
            stats["last_sale"] = last_sale_day.isoformat()

        stats["open_po"] = self._pm_open_purchase_figures(variant_ids)
        return stats

    @api.model
    def _pm_format_hour_range(self, hour):
        """``18`` -> ``"6-7 PM"``."""

        def label(value):
            suffix = "AM" if value % 24 < 12 else "PM"
            display = value % 12 or 12
            return display, suffix

        start_display, start_suffix = label(hour)
        end_display, end_suffix = label(hour + 1)
        if start_suffix == end_suffix:
            return "%s-%s %s" % (start_display, end_display, start_suffix)
        return "%s %s-%s %s" % (start_display, start_suffix, end_display, end_suffix)

    @api.model
    def _pm_open_purchase_figures(self, variant_ids):
        """Confirmed purchase lines for these variants that are not fully in yet."""
        lines = self.env["purchase.order.line"].search(
            [
                ("product_id", "in", variant_ids),
                ("state", "=", "purchase"),
            ]
        )
        outstanding = lines.filtered(lambda line: line.product_qty > line.qty_received)
        return {
            "orders": len(outstanding.order_id),
            "qty": round(sum(outstanding.mapped(lambda l: l.product_qty - l.qty_received)), 2),
        }

    # NOTE: stock adjustment is intentionally *not* re-implemented here. The
    # page's "Adjust stock" button calls Odoo's own
    # ``action_update_quantity_on_hand()`` (stock module) over RPC, so
    # inventory valuation and move history behave exactly as they do
    # everywhere else.
