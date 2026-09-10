# -*- coding: utf-8 -*-
{
    "name": "POS Reports Dashboard",
    "version": "18.0.1.0.0",
    "summary": "A single Reports page with Top Products, Periodic Sales, Sales by Hour and Sales Growth.",
    "description": """
Reports Dashboard
=================

Adds a **Reports** application - its own root menu, one page - holding the four
POS sales reports the store used to read on its previous system:

* **Top Product Sales** - product, SKU, quantity and amount for the selected
  period, sorted by quantity or by amount.
* **Periodic Sales** - Today / Week / Month / Quarter / Year to date, each one
  against the same period last year, with the swing between them.
* **Sales by Hours (Running Total)** - takings per hour of the day with a
  cumulative column and a transaction count.
* **Sales Growth** - gross sales for the last twelve months and the
  month-on-month growth.

Design constraints
------------------

* **Read-only.** No field, no stored aggregate, no cron. Everything is computed
  on demand by two ``@api.model`` methods that only read, so opening a report
  can never change a figure in the database.

* **No new models to secure.** The aggregates live on an ``AbstractModel``,
  which has no table and stores nothing. Each query is explicitly scoped to
  ``self.env.companies`` because raw SQL bypasses record rules.

* **Timezone-correct.** Days, hours, months and quarters are grouped in the
  user's timezone (``AT TIME ZONE`` in Postgres), not in UTC, so "today" and
  "9-10 AM" mean what the store means by them.
    """,
    "author": "Yogashna",
    "category": "Point of Sale",
    "license": "LGPL-3",
    "depends": [
        "point_of_sale",
        "web",
    ],
    "data": [
        "views/reports_dashboard_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "pos_reports_dashboard/static/src/reports_dashboard/reports_dashboard.scss",
            "pos_reports_dashboard/static/src/reports_dashboard/reports_dashboard.js",
            "pos_reports_dashboard/static/src/reports_dashboard/reports_dashboard.xml",
        ],
    },
    "installable": True,
    "application": True,
}
