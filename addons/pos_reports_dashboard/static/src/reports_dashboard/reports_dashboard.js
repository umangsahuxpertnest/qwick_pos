/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { formatCurrency } from "@web/core/currency";
import { formatFloat } from "@web/core/utils/numbers";

/** ``"2026-08-13"`` -> a Date pinned to UTC midnight.
 *
 *  Every date on this page is a *calendar* date in the store's timezone, which
 *  the server already resolved. Building them at UTC midnight keeps the
 *  browser's own timezone (and its DST jumps) out of the arithmetic below.
 */
function parseDay(iso) {
    const [year, month, day] = iso.split("-").map(Number);
    return new Date(Date.UTC(year, month - 1, day));
}

function formatDay(date) {
    return date.toISOString().slice(0, 10);
}

function addDays(date, days) {
    const next = new Date(date.getTime());
    next.setUTCDate(next.getUTCDate() + days);
    return next;
}

export class ReportsDashboard extends Component {
    static template = "pos_reports_dashboard.Dashboard";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");

        this.state = useState({
            loading: true,
            error: null,
            filters: null,
            data: null,
            dateFrom: null,
            dateTo: null,
            configId: null,
            topLimit: 10,
            topSort: "qty",
        });

        onWillStart(async () => {
            const filters = await this.orm.call(
                "pos.reports.dashboard",
                "get_dashboard_filters",
                []
            );
            this.state.filters = filters;
            this.state.dateFrom = filters.default_range.date_from;
            this.state.dateTo = filters.default_range.date_to;
            await this.load();
        });
    }

    // -- data --------------------------------------------------------------

    async load() {
        this.state.loading = true;
        this.state.error = null;
        try {
            this.state.data = await this.orm.call(
                "pos.reports.dashboard",
                "get_dashboard",
                [],
                {
                    date_from: this.state.dateFrom,
                    date_to: this.state.dateTo,
                    config_ids: this.state.configId ? [this.state.configId] : [],
                    top_limit: this.state.topLimit,
                    top_sort: this.state.topSort,
                }
            );
        } catch (error) {
            // A report that fails should say so in its own page rather than
            // throw the user into the generic error dialog with no way back.
            this.state.error = error.data?.message || error.message || _t("Could not load the reports.");
            this.state.data = null;
        } finally {
            this.state.loading = false;
        }
    }

    // -- filters -----------------------------------------------------------

    /** The presets, resolved against the store's today - not the browser's. */
    get presets() {
        const today = parseDay(this.state.filters.today);
        const monthStart = new Date(Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), 1));
        // getUTCDay() is 0 on Sunday; the server speaks isoweekday, where
        // Sunday is 7 and Monday is 1.
        const isoDow = today.getUTCDay() || 7;
        const weekStart = addDays(today, -((isoDow - this.state.filters.week_start + 7) % 7));
        const yesterday = addDays(today, -1);
        return [
            { key: "today", label: _t("Today"), from: today, to: today },
            { key: "yesterday", label: _t("Yesterday"), from: yesterday, to: yesterday },
            { key: "week", label: _t("This Week"), from: weekStart, to: today },
            { key: "month", label: _t("This Month"), from: monthStart, to: today },
            {
                key: "year",
                label: _t("This Year"),
                from: new Date(Date.UTC(today.getUTCFullYear(), 0, 1)),
                to: today,
            },
        ].map((preset) => ({
            ...preset,
            fromISO: formatDay(preset.from),
            toISO: formatDay(preset.to),
        }));
    }

    isActivePreset(preset) {
        return preset.fromISO === this.state.dateFrom && preset.toISO === this.state.dateTo;
    }

    async applyPreset(preset) {
        this.state.dateFrom = preset.fromISO;
        this.state.dateTo = preset.toISO;
        await this.load();
    }

    async onDateChange(which, ev) {
        const value = ev.target.value;
        if (!value) {
            // The native picker clears to "", which would send the server a
            // null bound and silently widen the range.
            ev.target.value = which === "from" ? this.state.dateFrom : this.state.dateTo;
            return;
        }
        if (which === "from") {
            this.state.dateFrom = value;
        } else {
            this.state.dateTo = value;
        }
        await this.load();
    }

    async onConfigChange(ev) {
        this.state.configId = ev.target.value ? Number(ev.target.value) : null;
        await this.load();
    }

    async setTopSort(sort) {
        if (this.state.topSort === sort) {
            return;
        }
        this.state.topSort = sort;
        await this.load();
    }

    async onTopLimitChange(ev) {
        this.state.topLimit = Number(ev.target.value);
        await this.load();
    }

    // -- formatting --------------------------------------------------------

    get currencyId() {
        return this.state.data?.meta.currency_id || this.state.filters?.currency_id;
    }

    money(value) {
        return formatCurrency(value || 0, this.currencyId);
    }

    /** Quantities are whole units far more often than not; don't print ".00". */
    qty(value) {
        const rounded = Math.round((value || 0) * 100) / 100;
        return formatFloat(rounded, { digits: [false, Number.isInteger(rounded) ? 0 : 2] });
    }

    integer(value) {
        return formatFloat(value || 0, { digits: [false, 0] });
    }

    /** ``null`` means "no base to compare against" - see ``_rd_change``. */
    percent(value) {
        if (value === null || value === undefined) {
            return "—";
        }
        const sign = value > 0 ? "+" : "";
        return `${sign}${formatFloat(value, { digits: [false, 2] })}%`;
    }

    trendClass(value) {
        if (value === null || value === undefined || Math.abs(value) < 0.005) {
            return "flat";
        }
        return value > 0 ? "up" : "down";
    }

    // -- navigation --------------------------------------------------------

    openProduct(productId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "product.product",
            res_id: productId,
            views: [[false, "form"]],
            target: "current",
        });
    }
}

registry.category("actions").add("pos_reports_dashboard.dashboard", ReportsDashboard);
