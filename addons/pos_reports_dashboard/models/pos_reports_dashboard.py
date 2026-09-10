# -*- coding: utf-8 -*-
"""Read-only aggregates behind the Reports dashboard.

Every figure on the page comes from the two ``@api.model`` methods below, and
both only read: this module declares no field, stores no aggregate and runs no
cron, so opening a report can never change a number in the database.

Why raw SQL. The page groups POS orders by *local* day, hour, month and
quarter. ``read_group`` cannot express "hour of the day in the user's
timezone", so the grouping is done in Postgres with ``AT TIME ZONE``. Raw SQL
bypasses record rules, which is why every query is explicitly scoped to
``self.env.companies`` and, when the user picks one, to a single register.
"""

from datetime import date, datetime, time, timedelta

import pytz
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError
from odoo.tools.misc import format_date

# POS order states that count as a realised sale. ``draft`` (an unpaid order
# still on a register) and ``cancel`` never appear in a sales figure.
POS_DONE_STATES = ("paid", "done", "invoiced")

# Rows shown by the Top Product Sales card, and the sorts it offers.
TOP_LIMITS = (10, 25, 50, 100)
TOP_SORTS = ("qty", "amount")
DEFAULT_TOP_LIMIT = 10

# Months on the Sales Growth card. One extra month is always read on top of
# these, because the oldest displayed month needs a baseline to grow from.
GROWTH_MONTHS = 12

# The five windows of the Periodic Sales card, in display order.
PERIODIC_WINDOWS = (
    ("today", "Today"),
    ("wtd", "Week to Date"),
    ("mtd", "Month to Date"),
    ("qtd", "Quarter to Date"),
    ("ytd", "Year to Date"),
)


class PosReportsDashboard(models.AbstractModel):
    """Aggregates for the ``pos_reports_dashboard.dashboard`` client action.

    Abstract on purpose: the dashboard needs no table, no record and no access
    rules of its own. It is a namespace for read-only queries.
    """

    _name = "pos.reports.dashboard"
    _description = "POS Reports Dashboard (read-only aggregates)"

    # ------------------------------------------------------------------
    # Public API (called over RPC by the client action)
    # ------------------------------------------------------------------
    @api.model
    def get_dashboard_filters(self):
        """Everything the page needs to draw its filter bar, fetched once.

        :return: dict with the selectable registers, today's date in the
            user's timezone, the currency to format with, and the date range
            the page opens on (month to date).
        """
        self._rd_check_access()
        today = self._rd_today()
        configs = (
            self.env["pos.config"]
            .sudo()
            .search([("company_id", "in", self.env.companies.ids)], order="name")
        )
        return {
            "configs": [{"id": config.id, "name": config.name} for config in configs],
            "today": today.isoformat(),
            "currency_id": self.env.company.currency_id.id,
            "tz": self._rd_timezone(),
            "top_limits": list(TOP_LIMITS),
            # 1 (Monday) .. 7 (Sunday) - the page's "This Week" preset has to
            # start the week where the Periodic Sales card starts it.
            "week_start": self._rd_week_start(today).isoweekday(),
            # Month to date rather than today: a dashboard that opens empty
            # every morning before the first sale reads as broken. "Today" is
            # one preset click away.
            "default_range": {
                "date_from": today.replace(day=1).isoformat(),
                "date_to": today.isoformat(),
            },
        }

    @api.model
    def get_dashboard(
        self,
        date_from=None,
        date_to=None,
        config_ids=None,
        top_limit=DEFAULT_TOP_LIMIT,
        top_sort="qty",
    ):
        """Compute the whole dashboard in one round trip.

        Only the summary strip, Top Product Sales and Sales by Hours follow the
        selected range. Periodic Sales is anchored on today by definition, and
        Sales Growth is always the last twelve months; both still honour the
        register filter. The card headers say so on the page.

        :param str date_from: first day of the range, inclusive (``YYYY-MM-DD``)
        :param str date_to: last day of the range, inclusive
        :param list config_ids: ``pos.config`` ids, or empty for every register
        :param int top_limit: rows on the Top Product Sales card
        :param str top_sort: ``"qty"`` or ``"amount"``
        :return: dict - ``meta``, ``summary``, ``top_products``, ``periodic``,
            ``hourly`` and ``growth``.
        """
        self._rd_check_access()

        today = self._rd_today()
        date_from = fields.Date.to_date(date_from) or today.replace(day=1)
        date_to = fields.Date.to_date(date_to) or today
        if date_from > date_to:
            date_from, date_to = date_to, date_from

        top_limit = int(top_limit or DEFAULT_TOP_LIMIT)
        if top_limit not in TOP_LIMITS:
            top_limit = DEFAULT_TOP_LIMIT
        if top_sort not in TOP_SORTS:
            top_sort = "qty"

        config_ids = [int(cid) for cid in (config_ids or [])]
        products = self._rd_product_totals(date_from, date_to, config_ids)
        hourly = self._rd_hourly(date_from, date_to, config_ids)

        return {
            "meta": {
                "today": today.isoformat(),
                "today_label": format_date(self.env, today),
                "date_from": date_from.isoformat(),
                "date_to": date_to.isoformat(),
                "range_label": self._rd_range_label(date_from, date_to),
                "days": (date_to - date_from).days + 1,
                "currency_id": self.env.company.currency_id.id,
                "current_year": today.year,
                "last_year": today.year - 1,
                "top_limit": top_limit,
                "top_sort": top_sort,
                "config_ids": config_ids,
            },
            "summary": self._rd_summary(products, hourly),
            "top_products": self._rd_top_products(products, top_limit, top_sort),
            "periodic": self._rd_periodic(today, config_ids),
            "hourly": hourly,
            "growth": self._rd_growth(today, config_ids),
        }

    # ------------------------------------------------------------------
    # Guards, timezone and formatting helpers
    # ------------------------------------------------------------------
    @api.model
    def _rd_check_access(self):
        """Reports are for internal users.

        The queries below run raw SQL, so nothing else would stop a portal or
        public user that got hold of the RPC endpoint from reading company-wide
        turnover.
        """
        if not self.env.user._is_internal():
            raise AccessError(self.env._("Only internal users can read POS reports."))

    @api.model
    def _rd_timezone(self):
        """Timezone the whole page is expressed in."""
        return self.env.user.tz or self.env.context.get("tz") or "UTC"

    @api.model
    def _rd_today(self):
        """Today as the store sees it, not as UTC sees it."""
        tz = pytz.timezone(self._rd_timezone())
        return pytz.utc.localize(fields.Datetime.now()).astimezone(tz).date()

    @api.model
    def _rd_bounds(self, date_from, date_to):
        """Local, inclusive day range -> the naive UTC half-open range to query.

        ``date_to`` is inclusive for the reader, so the upper bound returned is
        local midnight of the *next* day and every query below compares with
        ``<``. Doing it the other way (``<= 23:59:59``) drops the last second of
        the range, which is exactly when a closing sale lands.
        """
        tz = pytz.timezone(self._rd_timezone())
        start = tz.localize(datetime.combine(date_from, time.min))
        end = tz.localize(datetime.combine(date_to + timedelta(days=1), time.min))
        return (
            start.astimezone(pytz.utc).replace(tzinfo=None),
            end.astimezone(pytz.utc).replace(tzinfo=None),
        )

    @api.model
    def _rd_where(self, date_from, date_to, config_ids):
        """SQL fragment + params shared by every query on this page.

        The company clause is not optional: raw SQL sees no record rules, so
        this is the only thing keeping a multi-company database honest.
        """
        start, end = self._rd_bounds(date_from, date_to)
        clauses = [
            "po.state = ANY(%s)",
            "po.company_id = ANY(%s)",
            "po.date_order >= %s",
            "po.date_order < %s",
        ]
        params = [list(POS_DONE_STATES), self.env.companies.ids, start, end]
        if config_ids:
            clauses.append("po.config_id = ANY(%s)")
            params.append(config_ids)
        return " AND ".join(clauses), params

    @api.model
    def _rd_round(self, value):
        """Round a money figure to the company currency's precision."""
        return round(float(value or 0.0), self.env.company.currency_id.decimal_places)

    @api.model
    def _rd_change(self, current, previous):
        """Percentage swing, or ``None`` when there is no base to swing from.

        Returning ``None`` instead of a number is deliberate. A period compared
        against a zero base has no meaningful growth: the old system printed
        figures like "1726856.00" there, which reads as signal but is noise.
        The page shows a dash instead.
        """
        if not previous:
            return None
        return round((current - previous) / abs(previous) * 100.0, 2)

    @api.model
    def _rd_range_label(self, date_from, date_to):
        """``"12/08/2026"`` or ``"01/08/2026 - 13/08/2026"``, in the user's date format."""
        start = format_date(self.env, date_from)
        if date_from == date_to:
            return start
        return "%s - %s" % (start, format_date(self.env, date_to))

    @api.model
    def _rd_hour_label(self, hour):
        """``9`` -> ``"09:00 AM - 10:00 AM"``."""

        def clock(value):
            value %= 24
            suffix = "AM" if value < 12 else "PM"
            return "%02d:00 %s" % (value % 12 or 12, suffix)

        return "%s - %s" % (clock(hour), clock(hour + 1))

    @api.model
    def _rd_week_start(self, day):
        """First day of ``day``'s week, following the user's language setting."""
        lang = self.env["res.lang"]._lang_get(self.env.user.lang or "en_US")
        # res.lang.week_start is "1" (Monday) .. "7" (Sunday), same numbering
        # as date.isoweekday().
        first = int(lang.week_start or "1") if lang else 1
        return day - timedelta(days=(day.isoweekday() - first) % 7)

    # ------------------------------------------------------------------
    # Report 1 - Top Product Sales (+ the summary strip)
    # ------------------------------------------------------------------
    @api.model
    def _rd_product_totals(self, date_from, date_to, config_ids):
        """Quantity and amount sold per product over the range.

        Returned unsorted and unlimited: the same rows feed the Top Product
        Sales card and the "items sold" / "products sold" tiles, so slicing
        happens in python rather than in a second query.
        """
        where, params = self._rd_where(date_from, date_to, config_ids)
        self.env.cr.execute(
            """
            SELECT pol.product_id                AS product_id,
                   SUM(pol.qty)                  AS qty,
                   SUM(pol.price_subtotal_incl)  AS amount
              FROM pos_order_line pol
              JOIN pos_order po ON po.id = pol.order_id
             WHERE %s
          GROUP BY pol.product_id
            """
            % where,
            params,
        )
        return self.env.cr.dictfetchall()

    @api.model
    def _rd_top_products(self, rows, limit, sort):
        """The ``limit`` best rows of :meth:`_rd_product_totals`, named."""
        ranked = sorted(rows, key=lambda row: float(row[sort] or 0.0), reverse=True)[:limit]
        if not ranked:
            return []

        # display_default_code=False keeps the "[SKU] " prefix out of the name:
        # the SKU has its own column.
        products = (
            self.env["product.product"]
            .sudo()
            .with_context(display_default_code=False)
            .browse([row["product_id"] for row in ranked])
        )
        by_id = {product.id: product for product in products.exists()}

        top = []
        for row in ranked:
            product = by_id.get(row["product_id"])
            if not product:
                # Sold, then deleted. Better a placeholder row than a hole in
                # the totals above it.
                continue
            top.append(
                {
                    "id": product.id,
                    "name": product.display_name,
                    "sku": product.default_code or product.barcode or "",
                    "qty": round(float(row["qty"] or 0.0), 2),
                    "amount": self._rd_round(row["amount"]),
                }
            )
        return top

    @api.model
    def _rd_summary(self, product_rows, hourly_rows):
        """Headline tiles for the selected range.

        Gross and transactions are taken from the hourly rows (order level,
        counted once each) rather than from the product rows, so a discount or
        a rounding line cannot inflate them.
        """
        gross = sum(row["total"] for row in hourly_rows)
        orders = sum(row["orders"] for row in hourly_rows)
        return {
            "gross": self._rd_round(gross),
            "orders": orders,
            "avg_ticket": self._rd_round(gross / orders) if orders else 0.0,
            "items": round(sum(float(row["qty"] or 0.0) for row in product_rows), 2),
            "products": len(product_rows),
        }

    # ------------------------------------------------------------------
    # Report 2 - Periodic Sales
    # ------------------------------------------------------------------
    @api.model
    def _rd_periodic(self, today, config_ids):
        """Five to-date windows, each against the same window last year.

        Last year's window is the same calendar range shifted back twelve
        months (13 Aug 2026 -> 13 Aug 2025), so the row compares like with
        like on the calendar. Each row carries the two ranges it summed, which
        the page shows on hover - the comparison is only as clear as the dates
        behind it.
        """
        windows = self._rd_periodic_windows(today)
        # The earliest bound of all ten ranges is 1 January last year, so a
        # single day-grouped query over that span fills every row.
        earliest = min(start for start, _end in windows.values())
        daily = self._rd_daily_totals(earliest, today, config_ids)

        def total(start, end):
            return sum(
                amount for day, amount in daily.items() if start <= day <= end
            )

        rows = []
        for key, label in PERIODIC_WINDOWS:
            start, end = windows[key]
            prev_start, prev_end = start - relativedelta(years=1), end - relativedelta(years=1)
            current, previous = total(start, end), total(prev_start, prev_end)
            rows.append(
                {
                    "key": key,
                    "label": label,
                    "current": self._rd_round(current),
                    "previous": self._rd_round(previous),
                    "change": self._rd_change(current, previous),
                    "current_range": self._rd_range_label(start, end),
                    "previous_range": self._rd_range_label(prev_start, prev_end),
                }
            )
        return rows

    @api.model
    def _rd_periodic_windows(self, today):
        """``{key: (first day, last day)}`` for the five to-date windows."""
        quarter_month = 3 * ((today.month - 1) // 3) + 1
        return {
            "today": (today, today),
            "wtd": (self._rd_week_start(today), today),
            "mtd": (today.replace(day=1), today),
            "qtd": (date(today.year, quarter_month, 1), today),
            "ytd": (date(today.year, 1, 1), today),
        }

    @api.model
    def _rd_daily_totals(self, date_from, date_to, config_ids):
        """``{local date: gross}`` over the range."""
        where, params = self._rd_where(date_from, date_to, config_ids)
        self.env.cr.execute(
            """
            SELECT (po.date_order AT TIME ZONE 'UTC' AT TIME ZONE %%s)::date AS day,
                   SUM(po.amount_total)                                      AS total
              FROM pos_order po
             WHERE %s
          GROUP BY day
            """
            % where,
            [self._rd_timezone()] + params,
        )
        return {row["day"]: float(row["total"] or 0.0) for row in self.env.cr.dictfetchall()}

    # ------------------------------------------------------------------
    # Report 3 - Sales by Hours (Running Total)
    # ------------------------------------------------------------------
    @api.model
    def _rd_hourly(self, date_from, date_to, config_ids):
        """Takings per hour of the day, with a cumulative column.

        Over a multi-day range the hours stack across days, which turns the
        card into "the shape of a trading day this period". Hours with no sale
        are left out entirely rather than printed as zero rows.
        """
        where, params = self._rd_where(date_from, date_to, config_ids)
        self.env.cr.execute(
            """
            SELECT EXTRACT(HOUR FROM (po.date_order AT TIME ZONE 'UTC' AT TIME ZONE %%s))::int AS hour,
                   SUM(po.amount_total) AS total,
                   COUNT(*)             AS orders
              FROM pos_order po
             WHERE %s
          GROUP BY hour
          ORDER BY hour
            """
            % where,
            [self._rd_timezone()] + params,
        )

        rows, running = [], 0.0
        for row in self.env.cr.dictfetchall():
            total = float(row["total"] or 0.0)
            running += total
            rows.append(
                {
                    "hour": row["hour"],
                    "label": self._rd_hour_label(row["hour"]),
                    "total": self._rd_round(total),
                    "running": self._rd_round(running),
                    "orders": row["orders"],
                }
            )

        # A share of the busiest hour, so the page can draw a bar behind each
        # row without a second pass in javascript.
        peak = max((row["total"] for row in rows), default=0.0)
        for row in rows:
            row["share"] = round(row["total"] / peak * 100.0, 1) if peak > 0 else 0.0
        return rows

    # ------------------------------------------------------------------
    # Report 4 - Sales Growth
    # ------------------------------------------------------------------
    @api.model
    def _rd_growth(self, today, config_ids):
        """Gross sales per month for the last year, newest first.

        ``GROWTH_MONTHS + 1`` months are read and only ``GROWTH_MONTHS`` are
        returned: the oldest displayed month still needs the month before it to
        have something to grow from.
        """
        first_shown = today.replace(day=1) - relativedelta(months=GROWTH_MONTHS - 1)
        first_read = first_shown - relativedelta(months=1)

        where, params = self._rd_where(first_read, today, config_ids)
        self.env.cr.execute(
            """
            SELECT date_trunc('month', (po.date_order AT TIME ZONE 'UTC' AT TIME ZONE %%s))::date AS month,
                   SUM(po.amount_total) AS total,
                   COUNT(*)             AS orders
              FROM pos_order po
             WHERE %s
          GROUP BY month
          ORDER BY month
            """
            % where,
            [self._rd_timezone()] + params,
        )
        found = {row["month"]: row for row in self.env.cr.dictfetchall()}

        # Walk every month in the window, including the ones that sold nothing:
        # a gap in the middle of a growth series is itself the finding.
        rows, previous = [], None
        month = first_read
        while month <= today.replace(day=1):
            row = found.get(month)
            gross = float(row["total"] or 0.0) if row else 0.0
            if month >= first_shown:
                rows.append(
                    {
                        "key": month.isoformat(),
                        "label": format_date(self.env, month, date_format="MMMM yyyy"),
                        "gross": self._rd_round(gross),
                        "orders": row["orders"] if row else 0,
                        "growth": self._rd_change(gross, previous) if previous is not None else None,
                        "current": month.year == today.year and month.month == today.month,
                    }
                )
            previous = gross
            month += relativedelta(months=1)

        rows.reverse()
        return rows
