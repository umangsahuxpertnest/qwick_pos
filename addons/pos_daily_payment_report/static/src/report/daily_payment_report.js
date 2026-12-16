/** @odoo-module **/

import { Component, onMounted, onWillStart, onWillUnmount, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { formatCurrency } from "@web/core/currency";
import { download } from "@web/core/network/download";

// The bill-wise table draws at most this many rows; totals and Excel use all of them.
const BILL_SCREEN_LIMIT = 2000;

/** "2026-12-11" -> a Date at UTC midnight. Dates here are calendar days in
 *  the store's timezone (the server resolved "today"), so the arithmetic is
 *  kept in UTC to keep the browser's own timezone out of it. */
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

export class DailyPaymentReport extends Component {
    static template = "pos_daily_payment_report.Report";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = useState({
            filters: null,
            data: null,
            loading: true,
            error: null,
            dateFrom: null,
            dateTo: null,
            configId: "",
            includeWebsite: true,
            hideEmpty: false,
            downloading: false,
            view: "day",
            bills: null,
            billsError: null,
            billSearch: "",
        });

        onWillStart(async () => {
            const filters = await this.orm.call("pos.daily.payment.report", "get_filters", []);
            this.state.filters = filters;
            this.state.dateFrom = filters.default_range.date_from;
            this.state.dateTo = filters.default_range.date_to;
            if (!filters.mixed_currency) {
                await this.load();
            } else {
                this.state.loading = false;
            }
        });
        // Print rules only apply while this page is on screen.
        onMounted(() => document.body.classList.add("o_dpr_active"));
        onWillUnmount(() => document.body.classList.remove("o_dpr_active"));
    }

    // -- data ---------------------------------------------------------------

    get requestArgs() {
        return {
            date_from: this.state.dateFrom,
            date_to: this.state.dateTo,
            config_ids: this.state.configId ? [Number(this.state.configId)] : [],
            include_website: this.state.includeWebsite,
        };
    }

    /** A wrong range is stopped here, with the reason, before any request. */
    get rangeError() {
        const { dateFrom, dateTo, filters } = this.state;
        if (!dateFrom || !dateTo) {
            return _t("Pick a From date and a To date.");
        }
        if (dateFrom > dateTo) {
            return _t("The From date is after the To date.");
        }
        const days = (parseDay(dateTo) - parseDay(dateFrom)) / 86400000 + 1;
        if (days > filters.max_days) {
            return _t("Pick a period of at most %s days.", filters.max_days);
        }
        return null;
    }

    async load() {
        const request = (this.lastRequest = (this.lastRequest || 0) + 1);
        // The bill list follows the filters: drop it, and fetch it again when it is on screen.
        this.state.bills = null;
        if (this.state.view === "bill") {
            this.loadBills();
        } else {
            // A bill request still on its way is for the old filters: ignore its answer.
            this.lastBillsRequest = (this.lastBillsRequest || 0) + 1;
            this.billsLoading = false;
        }
        if (this.rangeError) {
            this.state.error = this.rangeError;
            this.state.data = null;
            this.state.loading = false;
            return;
        }
        this.state.loading = true;
        this.state.error = null;
        try {
            const data = await this.orm.call(
                "pos.daily.payment.report",
                "get_report",
                [],
                this.requestArgs
            );
            if (request === this.lastRequest) {
                this.state.data = data;
            }
        } catch (error) {
            if (request === this.lastRequest) {
                this.state.error =
                    error.data?.message || error.message || _t("Could not load the report.");
                this.state.data = null;
            }
        } finally {
            if (request === this.lastRequest) {
                this.state.loading = false;
            }
        }
    }

    async loadBills() {
        const request = (this.lastBillsRequest = (this.lastBillsRequest || 0) + 1);
        this.state.bills = null;
        this.state.billsError = null;
        if (this.rangeError) {
            this.state.billsError = this.rangeError;
            return;
        }
        this.billsLoading = true;
        try {
            const { date_from, date_to, config_ids } = this.requestArgs;
            const bills = await this.orm.call(
                "pos.daily.payment.report",
                "get_bills",
                [],
                { date_from, date_to, config_ids }
            );
            if (request === this.lastBillsRequest) {
                for (const row of bills.rows) {
                    row.search = [row.serial, row.receipt, row.customer, row.items, row.mode, row.label]
                        .join(" ")
                        .toLowerCase();
                }
                this.state.bills = bills;
            }
        } catch (error) {
            if (request === this.lastBillsRequest) {
                this.state.billsError =
                    error.data?.message || error.message || _t("Could not load the bills.");
            }
        } finally {
            if (request === this.lastBillsRequest) {
                this.billsLoading = false;
            }
        }
    }

    setView(view) {
        this.state.view = view;
        if (view === "bill" && !this.state.bills && !this.billsLoading) {
            this.loadBills();
        }
    }

    // -- filters ------------------------------------------------------------

    get presets() {
        const today = parseDay(this.state.filters.today);
        const yesterday = addDays(today, -1);
        const monthStart = new Date(Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), 1));
        const lastMonthEnd = addDays(monthStart, -1);
        const lastMonthStart = new Date(
            Date.UTC(lastMonthEnd.getUTCFullYear(), lastMonthEnd.getUTCMonth(), 1)
        );
        return [
            { key: "today", label: _t("Today"), from: today, to: today },
            { key: "yesterday", label: _t("Yesterday"), from: yesterday, to: yesterday },
            { key: "month", label: _t("This Month"), from: monthStart, to: today },
            { key: "last_month", label: _t("Last Month"), from: lastMonthStart, to: lastMonthEnd },
            {
                key: "fy",
                label: _t("This Financial Year"),
                from: parseDay(this.state.filters.fy_from),
                to: today,
            },
        ];
    }

    isActivePreset(preset) {
        return (
            this.state.dateFrom === formatDay(preset.from) &&
            this.state.dateTo === formatDay(preset.to)
        );
    }

    applyPreset(preset) {
        this.state.dateFrom = formatDay(preset.from);
        this.state.dateTo = formatDay(preset.to);
        this.load();
    }

    onDateFrom(ev) {
        this.state.dateFrom = ev.target.value;
        this.load();
    }

    onDateTo(ev) {
        this.state.dateTo = ev.target.value;
        this.load();
    }

    onConfig(ev) {
        this.state.configId = ev.target.value;
        this.load();
    }

    onWebsite(ev) {
        this.state.includeWebsite = ev.target.checked;
        this.load();
    }

    onHideEmpty(ev) {
        this.state.hideEmpty = ev.target.checked;
    }

    onBillSearch(ev) {
        this.state.billSearch = ev.target.value;
    }

    // -- display ------------------------------------------------------------

    money(amount) {
        return formatCurrency(amount || 0, this.state.data?.currency_id || this.state.filters.currency_id);
    }

    /** Zero shows as a dash, so the days that did take money stand out. */
    cell(amount) {
        return amount ? this.money(amount) : "–";
    }

    share(amount) {
        const total = this.state.data?.totals.total;
        if (!total || !amount) {
            return "";
        }
        const percent = `${Math.round((amount / total) * 1000) / 10}%`;
        return _t("%s of collection", percent);
    }

    get rows() {
        const rows = this.state.data?.rows || [];
        return this.state.hideEmpty ? rows.filter((row) => !row.empty) : rows;
    }

    /** Bills matching the search box (all bills when it is empty). */
    get billRows() {
        const rows = this.state.bills?.rows || [];
        const query = this.state.billSearch.trim().toLowerCase();
        return query ? rows.filter((row) => row.search.includes(query)) : rows;
    }

    get billRowsShown() {
        return this.billRows.slice(0, BILL_SCREEN_LIMIT);
    }

    get billNotice() {
        const total = this.state.bills?.count || 0;
        if (this.billRows.length === total && this.billRows.length <= BILL_SCREEN_LIMIT) {
            return null;
        }
        return _t(
            "Showing %s of %s bills. The totals and the Excel file always include every bill.",
            this.billRowsShown.length,
            total
        );
    }

    get billEmptyText() {
        return this.state.bills?.count ? _t("No bills match the search.") : _t("No bills in this period.");
    }

    /** Columns of the bill table: 8 always, IGST and Other tax only when the period has them. */
    get billColspan() {
        return 8 + (this.state.bills?.has_igst ? 1 : 0) + (this.state.bills?.has_other ? 1 : 0);
    }

    get counterLabel() {
        const config = this.state.filters.configs.find(
            (c) => String(c.id) === String(this.state.configId)
        );
        return config ? config.name : _t("All counters");
    }

    get showStoreColumn() {
        return (this.state.filters?.stores || []).length > 1;
    }

    openSource(source) {
        if (source.kind === "pos") {
            this.action.doAction({
                type: "ir.actions.act_window",
                res_model: "pos.payment.method",
                res_id: source.res_id,
                views: [[false, "form"]],
                target: "current",
            });
        }
    }

    // -- output -------------------------------------------------------------

    async downloadExcel() {
        if (this.rangeError || this.state.downloading) {
            return;
        }
        this.state.downloading = true;
        try {
            const args = this.requestArgs;
            const scope = {
                date_from: args.date_from,
                date_to: args.date_to,
                company_ids: this.state.filters.company_ids.join(","),
                config_ids: args.config_ids.join(","),
            };
            if (this.state.view === "bill") {
                await download({ url: "/pos_daily_payment_report/bills_xlsx", data: scope });
            } else {
                await download({
                    url: "/pos_daily_payment_report/xlsx",
                    data: { ...scope, include_website: args.include_website ? "1" : "0" },
                });
            }
        } finally {
            this.state.downloading = false;
        }
    }

    print() {
        window.print();
    }
}

registry.category("actions").add("pos_daily_payment_report.report", DailyPaymentReport);
