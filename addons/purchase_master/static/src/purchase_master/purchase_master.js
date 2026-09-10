/** @odoo-module **/

import { Component, onMounted, onWillStart, useExternalListener, useState } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { _t } from "@web/core/l10n/translation";
import {
    deserializeDate,
    deserializeDateTime,
    formatDate,
    serializeDateTime,
} from "@web/core/l10n/dates";
import { useBus, useService } from "@web/core/utils/hooks";
import { useDebounced } from "@web/core/utils/timing";
import { useModel } from "@web/model/model";
import { RelationalModel } from "@web/model/relational_model/relational_model";
import { Field } from "@web/views/fields/field";
import { formatFloat, formatMonetary } from "@web/views/fields/formatters";

import {
    DRAWER_CARDS,
    HIDDEN_CARDS,
    LINE_COLUMNS,
    LINE_READONLY,
    LOCKED_LINE_STATES,
    ORDER_CARDS,
    ORDER_READONLY,
    SIMPLE_DRAWERS,
    loadPurchaseMasterSpec,
    visible,
} from "./schema";

/** Where the column chooser remembers its state. */
const COLUMN_PREFS_KEY = "purchase_master.columns";

/**
 * Optional stat block -> the card that consumes it.
 *
 * Each block costs its own queries on the server, so a card taken off the
 * page in HIDDEN_CARDS stops asking for the figures behind it as well.
 */
const STAT_BLOCK_CARDS = { vendor: "history", receipts: "receipts", bills: "billing" };

/** Board page size. */
const BOARD_LIMIT = 120;

/**
 * Status chips of the board, in display order.
 *
 * "All" leads and is the default: `purchase_no_rfq` clears the domain of
 * `purchase.purchase_form_action`, so the menu this page replaces listed every
 * order, and landing anywhere narrower would silently hide rows the buyers are
 * used to seeing. "Late" carries no states of its own - it uses the domain the
 * server built for the counter, so the chip and its number always agree.
 */
const BOARD_FILTERS = [
    { key: "all", states: null },
    { key: "open", states: ["draft", "sent", "to approve", "purchase"] },
    { key: "draft", states: ["draft", "sent"] },
    { key: "to approve", states: ["to approve"] },
    { key: "purchase", states: ["purchase"] },
    { key: "done", states: ["done"] },
    { key: "late", states: null, late: true },
    { key: "cancel", states: ["cancel"] },
];

/** Badge tone per order state. */
const STATE_TONE = {
    draft: "neutral",
    sent: "info",
    "to approve": "warn",
    purchase: "ok",
    done: "ok",
    cancel: "bad",
};

const RECEIPT_TONE = { pending: "warn", partial: "info", full: "ok" };
const INVOICE_TONE = { no: "neutral", "to invoice": "warn", invoiced: "ok" };

/** Header states in which the whole workflow bar is meaningless. */
const CANCELLABLE_STATES = ["draft", "sent", "to approve", "purchase"];

function readColumnPrefs() {
    try {
        return JSON.parse(browser.localStorage.getItem(COLUMN_PREFS_KEY)) || {};
    } catch {
        // A corrupted preference must not cost the user the whole grid.
        return {};
    }
}

function writeColumnPrefs(prefs) {
    try {
        browser.localStorage.setItem(COLUMN_PREFS_KEY, JSON.stringify(prefs));
    } catch {
        // Private-browsing quota errors are not worth a notification.
    }
}

/** Format a value that may be a luxon DateTime (datapoint) or a SQL string (RPC). */
function asDate(value) {
    if (!value) {
        return "—";
    }
    return formatDate(typeof value === "string" ? deserializeDateTime(value) : value);
}

// ---------------------------------------------------------------------------
// Order board
// ---------------------------------------------------------------------------

class PurchaseBoard extends Component {
    static template = "purchase_master.Board";
    static props = { spec: Object, config: Object, onSelect: Function, onCreate: Function };

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            query: "",
            filter: "all",
            orders: [],
            loading: true,
            board: null,
        });
        this.onQueryInput = useDebounced(() => this.search(), 300);
        onWillStart(async () => {
            await Promise.all([this.search(), this.loadBoard()]);
        });
    }

    // -- layout --------------------------------------------------------------

    get filters() {
        const labels = this.props.spec.stateLabels;
        const counts = (this.state.board && this.state.board.counts) || {};
        const named = {
            open: _t("Open"),
            late: _t("Late"),
            all: _t("All"),
            draft: labels.draft || _t("Draft"),
        };
        const countFor = (filter) => {
            if (filter.key === "late") {
                return this.state.board ? this.state.board.late_count : null;
            }
            if (!filter.states) {
                return null;
            }
            return filter.states.reduce((total, state) => total + (counts[state] || 0), 0);
        };
        return BOARD_FILTERS.map((filter) => ({
            key: filter.key,
            label: named[filter.key] || labels[filter.key] || filter.key,
            count: countFor(filter),
            active: this.state.filter === filter.key,
        }));
    }

    get columns() {
        const has = this.props.spec.has;
        return [
            { name: "name", label: _t("Reference") },
            { name: "partner_id", label: _t("Vendor") },
            { name: "date_order", label: _t("Order date") },
            { name: "date_planned", label: _t("Expected") },
            { name: "user_id", label: _t("Buyer") },
            { name: "state", label: _t("Status"), badge: true },
            { name: "receipt_status", label: _t("Receipt"), badge: true },
            { name: "invoice_status", label: _t("Billing"), badge: true },
            { name: "amount_untaxed", label: _t("Untaxed"), align: "r" },
            { name: "amount_total", label: _t("Total"), align: "r" },
        ].filter((column) => has(column.name));
    }

    // -- data ----------------------------------------------------------------

    get domain() {
        const filter = BOARD_FILTERS.find((f) => f.key === this.state.filter) || BOARD_FILTERS[0];
        const domain = [];
        if (filter.states) {
            domain.push(["state", "in", filter.states]);
        }
        if (filter.late) {
            // Prefer the server's own definition so the chip matches its count;
            // fall back to the date test alone if the board call failed.
            const late = this.state.board && this.state.board.late_domain;
            if (late) {
                domain.push(...late);
            } else {
                domain.push(["date_planned", "<", serializeDateTime(luxon.DateTime.now())]);
            }
        }
        const query = this.state.query.trim();
        if (query) {
            domain.push(
                "|",
                "|",
                "|",
                ["name", "ilike", query],
                ["partner_id", "ilike", query],
                ["partner_ref", "ilike", query],
                ["origin", "ilike", query]
            );
        }
        return domain;
    }

    async search() {
        this.state.loading = true;
        const names = this.columns.map((column) => column.name).concat(["currency_id"]);
        const fields = names.filter((name, index) => names.indexOf(name) === index);
        try {
            this.state.orders = await this.orm.searchRead("purchase.order", this.domain, fields, {
                limit: BOARD_LIMIT,
                order: "date_order desc, id desc",
            });
        } catch {
            this.state.orders = [];
        }
        this.state.loading = false;
    }

    async loadBoard() {
        try {
            this.state.board = await this.orm.call(
                "purchase.order",
                "get_purchase_master_board",
                []
            );
        } catch {
            // KPIs are decoration; a failure here must not blank the board.
            this.state.board = null;
        }
    }

    // -- interaction ---------------------------------------------------------

    onInput(ev) {
        this.state.query = ev.target.value;
        this.onQueryInput();
    }

    async setFilter(key) {
        this.state.filter = key;
        await this.search();
    }

    // -- KPI ribbon ----------------------------------------------------------

    get kpis() {
        const board = this.state.board;
        const currencyId = board ? board.company_currency_id : false;
        const money = (value) => formatMonetary(value || 0, { currencyId });
        return [
            {
                tone: "v",
                icon: "cart",
                key: _t("Open orders"),
                value: board ? `${board.open_count}` : "—",
                note: board ? money(board.open_amount) : "",
            },
            {
                tone: "a",
                icon: "alert",
                key: _t("Late"),
                value: board ? `${board.late_count}` : "—",
                note: _t("past expected arrival"),
                noteTone: board && board.late_count ? "trend-dn" : "",
            },
            {
                tone: "b",
                icon: "truck",
                key: _t("Awaiting receipt"),
                value: board ? `${board.to_receive_count}` : "—",
            },
            {
                tone: "g",
                icon: "invoice",
                key: _t("To bill"),
                value: board ? `${board.to_bill_count}` : "—",
            },
            {
                tone: "v",
                icon: "chart",
                key: _t("Committed this month"),
                value: board ? money(board.month.amount) : "—",
                note: board ? _t("· %s orders", board.month.count) : "",
            },
        ];
    }

    // -- formatting ----------------------------------------------------------

    cell(order, column) {
        const value = order[column.name];
        switch (column.name) {
            case "amount_untaxed":
            case "amount_total":
                return formatMonetary(value || 0, {
                    currencyId: order.currency_id && order.currency_id[0],
                });
            case "date_order":
            case "date_planned":
                return asDate(value);
            case "partner_id":
            case "user_id":
                return value ? value[1] : "—";
            default:
                return value || "—";
        }
    }

    badge(order, column) {
        const value = order[column.name];
        if (!value) {
            return null;
        }
        // Billing status is meaningless before the order is committed - the
        // standard form hides it in the same states, rather than stamping
        // "Nothing to Bill" on every draft.
        if (column.name === "invoice_status" && !["purchase", "done"].includes(order.state)) {
            return null;
        }
        const tones = {
            state: STATE_TONE,
            receipt_status: RECEIPT_TONE,
            invoice_status: INVOICE_TONE,
        }[column.name];
        return { label: this.label(column.name, value), tone: (tones && tones[value]) || "neutral" };
    }

    label(fieldName, value) {
        const definition = this.props.spec.fields[fieldName];
        const entry = ((definition && definition.selection) || []).find(
            (option) => option[0] === value
        );
        return entry ? entry[1] : value;
    }

    /**
     * Mirrors `_pmx_late_domain`: past due and not fully received. `done` is
     * deliberately not an escape hatch - locked orders are still awaiting goods
     * on a database that auto-locks on confirmation.
     */
    isLate(order) {
        if (!order.date_planned || order.state === "cancel") {
            return false;
        }
        if (order.receipt_status === "full") {
            return false;
        }
        return deserializeDateTime(order.date_planned) < luxon.DateTime.now();
    }
}

// ---------------------------------------------------------------------------
// Order page
// ---------------------------------------------------------------------------

class PurchaseOrderPage extends Component {
    static template = "purchase_master.Order";
    static components = { Field };
    static props = {
        spec: Object,
        config: Object,
        resId: [Number, Boolean],
        onBack: Function,
        onOpen: Function,
    };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");

        // Odoo's own model layer drives the record. Every read, onchange,
        // x2many command and write goes through the same code path a standard
        // form view uses, which is what keeps hn_utility's packaging-price
        // chain and the core price/date computes intact.
        const model = useModel(RelationalModel, {
            config: {
                resModel: "purchase.order",
                resId: this.props.resId || false,
                resIds: this.props.resId ? [this.props.resId] : [],
                fields: this.props.spec.fields,
                activeFields: this.props.spec.activeFields,
                isMonoRecord: true,
                mode: "edit",
                context: { ...user.context },
            },
        });

        // Subscribe on the *raw* model: `bus` is an EventBus, and calling
        // addEventListener through a reactive proxy trips its internal slot
        // check.
        useBus(model.bus, "update", () => {
            this.syncLineModes();
            this.render(true);
        });

        // `useState` is what makes the datapoints reactive for this component,
        // exactly as FormController does (`useState(useModel(...))`).
        // `RelationalModel` never fires its own bus for datapoint mutations - it
        // relies on the reactivity of Record/StaticList - so without this
        // wrapper nothing re-renders when a line changes: `addNewRecord` pushed
        // the new line into the list and it stayed invisible, and `delete` left
        // the removed line on screen.
        this.model = useState(model);

        this.ui = useState({
            drawer: null,
            saving: false,
            menu: false,
            colMenu: false,
            cols: readColumnPrefs(),
        });
        this.stats = useState({ loaded: false, data: null });

        this.layout = this.buildLayout();

        // Close the popovers on any outside click. Both togglers and both
        // panels stop propagation, so this only ever sees real outside clicks.
        useExternalListener(window, "click", () => {
            this.ui.menu = false;
            this.ui.colMenu = false;
        });

        onWillStart(() => this.loadStats());

        // Putting the saved lines into edit mode has to happen here, not in
        // `onWillStart` and not from the bus:
        //
        // - OWL runs a component's `onWillStart` hooks in parallel, and
        //   `useModel` loads the record from one of them, so a sibling hook
        //   cannot assume `model.root` exists yet.
        // - `RelationalModel` only fires its "update" bus on `load()`; every
        //   datapoint mutation after that rides on Record/StaticList
        //   reactivity instead. And `useBus` attaches through `useEffect`,
        //   i.e. after the first render - so the one bus event the initial
        //   load does fire has already gone by.
        //
        // `onMounted` is the first point where the root record is guaranteed
        // loaded, so it is where the grid becomes editable.
        onMounted(() => this.syncLineModes());
    }

    // -- layout --------------------------------------------------------------

    buildLayout() {
        const { has, hasLine } = this.props.spec;
        const hidden = new Set(HIDDEN_CARDS);
        const cards = {};
        for (const [key, entries] of Object.entries(ORDER_CARDS)) {
            // A hidden card still resolves to an empty list rather than being
            // absent, so `layout.cards.x.length` stays a safe test everywhere.
            cards[key] = hidden.has(key) ? [] : visible(entries, has);
        }
        return {
            hidden,
            cards,
            drawers: Object.fromEntries(
                Object.entries(SIMPLE_DRAWERS).map(([key, drawer]) => [
                    key,
                    { ...drawer, fields: visible(drawer.fields, has) },
                ])
            ),
            allColumns: LINE_COLUMNS.filter(
                (column) =>
                    hasLine(column.name) &&
                    (!column.config || this.props.config[column.config] !== false)
            ),
        };
    }

    get record() {
        return this.model.root;
    }

    has(name) {
        return this.props.spec.has(name);
    }

    /**
     * Is this card on screen? Driven by HIDDEN_CARDS alone - the per-card
     * `t-if` in the template keeps its own "is there anything to show" test.
     */
    showCard(key) {
        return !this.layout.hidden.has(key);
    }

    // -- field rendering -----------------------------------------------------

    /**
     * Props for Odoo's `Field` component.
     *
     * Passing no `fieldInfo` means `extractProps` is skipped, so anything a
     * widget needs (currency field, readonly) is handed over directly.
     */
    fieldProps(record, entry, options = {}) {
        const props = { record, name: entry.name };
        if (entry.widget) {
            props.type = entry.widget;
        }
        if (entry.currencyField && record.fields[entry.currencyField]) {
            props.currencyField = entry.currencyField;
        }
        // Without a `fieldInfo`, `Field` reads readonly from its props only - it
        // never looks at the record's activeFields - so a field the server owns
        // (price_subtotal, qty_invoiced, markup, ...) would render as an
        // editable input.
        const readonly =
            options.readonly || entry.readonly || Boolean(record.fields[entry.name]?.readonly);
        if (readonly) {
            props.readonly = true;
        }
        return props;
    }

    /** Readonly rule for a header field, transcribed from the standard form. */
    headerReadonly(entry) {
        if (entry.readonly) {
            return true;
        }
        const rule = ORDER_READONLY[entry.name];
        return Boolean(rule && rule(this.record));
    }

    // -- formatting ----------------------------------------------------------

    get currencyId() {
        const currency = this.record.data.currency_id;
        return currency && currency[0];
    }

    amount(value, currencyId) {
        return formatMonetary(value || 0, { currencyId: currencyId || this.currencyId });
    }

    quantity(value) {
        return formatFloat(value || 0, { digits: [16, 2], humanReadable: false });
    }

    date(value) {
        return asDate(value);
    }

    dateOnly(value) {
        return value ? formatDate(deserializeDate(value)) : "—";
    }

    label(fieldName, value) {
        const definition = this.props.spec.fields[fieldName];
        const entry = ((definition && definition.selection) || []).find(
            (option) => option[0] === value
        );
        return entry ? entry[1] : value;
    }

    // -- header --------------------------------------------------------------

    get orderName() {
        const name = this.record.data.name;
        return !name || name === "New" ? _t("New purchase order") : name;
    }

    get state() {
        return this.record.data.state;
    }

    get isNew() {
        return this.record.isNew;
    }

    get isDirty() {
        return Boolean(this.record.dirty);
    }

    get vendorName() {
        const partner = this.record.data.partner_id;
        return partner ? partner[1] : _t("No vendor yet");
    }

    get badges() {
        const data = this.record.data;
        const badges = [
            {
                label: this.props.spec.stateLabels[data.state] || data.state,
                tone: STATE_TONE[data.state] || "neutral",
                dot: true,
            },
        ];
        if (this.has("receipt_status") && data.receipt_status) {
            badges.push({
                label: this.label("receipt_status", data.receipt_status),
                tone: RECEIPT_TONE[data.receipt_status] || "neutral",
            });
        }
        // Billing status only means something once the order is committed -
        // the standard form hides it in draft/sent/to approve/cancel, where it
        // would read "Nothing to Bill" on every brand new order.
        if (
            this.has("invoice_status") &&
            data.invoice_status &&
            ["purchase", "done"].includes(data.state)
        ) {
            badges.push({
                label: this.label("invoice_status", data.invoice_status),
                tone: INVOICE_TONE[data.invoice_status] || "neutral",
            });
        }
        if (this.isLate) {
            badges.push({ label: _t("Late"), tone: "bad" });
        }
        return badges;
    }

    /** Mirrors `_pmx_late_domain`: past due and not fully received. */
    get isLate() {
        const data = this.record.data;
        if (!data.date_planned || data.state === "cancel") {
            return false;
        }
        if (data.receipt_status === "full") {
            return false;
        }
        return data.date_planned < luxon.DateTime.now();
    }

    /**
     * The status rail. `to approve` only shows up when the order is actually
     * sitting there, so a database without double validation keeps a four-step
     * rail instead of a permanently greyed-out fifth step.
     */
    get steps() {
        const labels = this.props.spec.stateLabels;
        const flow = ["draft", "sent", "purchase", "done"];
        if (this.state === "to approve") {
            flow.splice(2, 0, "to approve");
        }
        const current = flow.indexOf(this.state);
        return flow.map((key, index) => ({
            key,
            label: labels[key] || key,
            done: current > index,
            active: current === index,
        }));
    }

    get headerStats() {
        const data = this.record.data;
        const stats = [];
        if (this.has("amount_untaxed")) {
            stats.push({ key: _t("Untaxed"), value: this.amount(data.amount_untaxed) });
        }
        if (this.has("amount_tax")) {
            stats.push({ key: _t("Taxes"), value: this.amount(data.amount_tax) });
        }
        if (this.has("amount_total")) {
            stats.push({ key: _t("Total"), value: this.amount(data.amount_total), tone: "big" });
        }
        return stats;
    }

    get kpis() {
        const data = this.record.data;
        const progress = this.stats.data ? this.stats.data.progress : null;
        const ordered = progress ? progress.ordered : 0;
        const share = (value) => (ordered ? Math.round((value / ordered) * 100) : 0);
        const vendor = this.stats.data ? this.stats.data.vendor : null;
        const onTime = vendor && vendor.on_time_rate !== null ? `${vendor.on_time_rate}%` : null;

        return [
            {
                tone: "v",
                icon: "dollar",
                key: _t("Order total"),
                value: this.amount(data.amount_total),
                note: this.has("amount_untaxed")
                    ? _t("· %s untaxed", this.amount(data.amount_untaxed))
                    : "",
            },
            {
                tone: "b",
                icon: "box",
                key: _t("Lines"),
                value: `${this.productLines.length}`,
                note: ordered ? _t("· %s units", this.quantity(ordered)) : "",
            },
            {
                tone: "g",
                icon: "truck",
                key: _t("Received"),
                value: progress ? `${share(progress.received)}%` : "—",
                note: progress ? _t("· %s units", this.quantity(progress.received)) : "",
            },
            {
                tone: "a",
                icon: "invoice",
                key: _t("Billed"),
                value: progress ? `${share(progress.billed)}%` : "—",
                note: progress ? _t("· %s units", this.quantity(progress.billed)) : "",
            },
            {
                tone: "v",
                icon: "calendar",
                key: _t("Expected arrival"),
                value: this.has("date_planned") ? this.date(data.date_planned) : "—",
                note: onTime ? _t("· %s on time", onTime) : "",
                noteTone: this.isLate ? "trend-dn" : "",
            },
        ];
    }

    // -- the line grid -------------------------------------------------------

    get lineList() {
        // `record` is undefined until the model's own onWillStart resolves, and
        // the bus handler can fire against a half-built component.
        const record = this.record;
        if (!record || !this.has("order_line")) {
            return null;
        }
        return record.data.order_line;
    }

    get lines() {
        const list = this.lineList;
        return list ? list.records : [];
    }

    get productLines() {
        return this.lines.filter((line) => !line.data.display_type);
    }

    /** Lines are frozen wholesale once the order is locked or cancelled. */
    get linesLocked() {
        return LOCKED_LINE_STATES.includes(this.state);
    }

    get columns() {
        return this.layout.allColumns.filter((column) => {
            if (column.states && !column.states.includes(this.state)) {
                return false;
            }
            return this.columnVisible(column);
        });
    }

    columnVisible(column) {
        const preference = this.ui.cols[column.name];
        if (preference === undefined) {
            return column.optional !== "hide";
        }
        return preference;
    }

    toggleColumn(column) {
        this.ui.cols[column.name] = !this.columnVisible(column);
        writeColumnPrefs({ ...this.ui.cols });
    }

    cellReadonly(line, column) {
        if (this.linesLocked || column.readonly) {
            return true;
        }
        const rule = LINE_READONLY[column.name];
        return Boolean(rule && rule(line, this.record));
    }

    /** Green below the product's current cost, red above it. */
    cellTone(line, column) {
        if (column.tone !== "cost" || !this.props.spec.hasLine("is_above_cost")) {
            return "";
        }
        return line.data.is_above_cost ? "neg" : "pos";
    }

    lineTitle(line) {
        return line.data.display_type === "line_section"
            ? _t("Section")
            : line.data.display_type === "line_note"
            ? _t("Note")
            : "";
    }

    /**
     * Put every line into edit mode.
     *
     * Sub-records of an x2many are created readonly (`static_list.js` defaults
     * their config mode to "readonly") and `Field` forces `readonly` whenever
     * the datapoint is not in edition, so an inline-editable grid has to flip
     * them itself. The re-entrancy guard matters: `switchMode` notifies the
     * model, which lands back here through the bus.
     */
    async syncLineModes() {
        const list = this.lineList;
        if (!list || this._syncingModes) {
            return;
        }
        const wanted = this.linesLocked ? "readonly" : "edit";
        const stale = list.records.filter((line) => line.isInEdition !== (wanted === "edit"));
        if (!stale.length) {
            return;
        }
        this._syncingModes = true;
        try {
            // Fired together rather than awaited one by one: each `switchMode`
            // queues on the model mutex and notifies, so a sequential loop over
            // a fifty-line order would mean fifty round trips and fifty
            // re-renders before the grid becomes usable.
            await Promise.all(stale.map((line) => line.switchMode(wanted)));
        } finally {
            this._syncingModes = false;
        }
    }

    async addLine(displayType) {
        const params = { position: "bottom", mode: "edit" };
        if (displayType) {
            params.context = { default_display_type: displayType };
        }
        await this.lineList.addNewRecord(params);
    }

    async removeLine(line) {
        await this.lineList.delete(line);
    }

    // -- data ----------------------------------------------------------------

    get statBlocks() {
        return Object.keys(STAT_BLOCK_CARDS).filter((block) =>
            this.showCard(STAT_BLOCK_CARDS[block])
        );
    }

    async loadStats() {
        if (!this.props.resId) {
            this.stats.loaded = true;
            this.stats.data = null;
            return;
        }
        this.stats.loaded = false;
        try {
            this.stats.data = await this.orm.call(
                "purchase.order",
                "get_purchase_master_stats",
                [[this.props.resId]],
                { blocks: this.statBlocks }
            );
        } catch {
            // Vendor history and receipts are decoration; a failure here must
            // not blank the page.
            this.stats.data = null;
        }
        this.stats.loaded = true;
    }

    async reload() {
        await this.record.load();
        // A load rebuilds the line datapoints, and they come back readonly.
        await this.syncLineModes();
        await this.loadStats();
    }

    // -- save / discard ------------------------------------------------------

    /**
     * @param {Object} [options]
     * @param {string} [options.message] toast to show; omit for the default
     * @param {boolean} [options.silent] save without any toast
     * @returns {Promise<boolean>} false when the record is invalid
     */
    async save(options = {}) {
        if (this.ui.saving) {
            return false;
        }
        this.ui.saving = true;
        try {
            const wasNew = this.record.isNew;
            // `save()` returns false when a field is invalid, and throws when
            // the server rejects the write (a UserError on confirm, the line
            // SQL constraint, ...). Either way we stay on the page.
            const saved = await this.record.save();
            if (!saved) {
                return false;
            }
            // Saving re-reads the record, so the lines are readonly again.
            await this.syncLineModes();
            if (!options.silent) {
                this.notification.add(options.message || _t("Purchase order saved"), {
                    type: "success",
                });
            }
            if (wasNew) {
                // Hand the new id to the shell, which re-keys this component
                // onto the saved record.
                this.props.onOpen(this.record.resId);
            } else {
                await this.loadStats();
            }
            return true;
        } finally {
            this.ui.saving = false;
        }
    }

    async discard() {
        if (this.record.isNew) {
            this.props.onBack();
            return;
        }
        this.ui.drawer = null;
        await this.record.discard();
        await this.syncLineModes();
    }

    // -- workflow ------------------------------------------------------------

    /**
     * Buttons of the standard header, in the same states and with the same
     * contexts. Print is not gated on the state because `purchase_no_rfq` adds
     * an always-visible Print alongside the two core ones.
     */
    get actions() {
        const empty = { primary: null, secondary: [], menu: [] };
        if (this.isNew) {
            return empty;
        }
        const data = this.record.data;
        const state = data.state;
        const manager = this.props.config.is_manager;
        const hasLines = this.productLines.length > 0;
        const billable =
            ["purchase", "done"].includes(state) && hasLines && this.has("invoice_status");
        const billNow = billable && !["no", "invoiced"].includes(data.invoice_status);

        // Goods still outstanding. `receipt_status` is purchase_stock's own
        // field, so "full" is the only value that means nothing is left to
        // take in - "pending", "partial" and an unset value all are.
        const receivable =
            this.props.config.has_receipts &&
            ["purchase", "done"].includes(state) &&
            this.has("incoming_picking_count") &&
            data.incoming_picking_count > 0 &&
            (!this.has("receipt_status") || data.receipt_status !== "full");

        let primary = null;
        if (["draft", "sent"].includes(state)) {
            primary = {
                method: "button_confirm",
                label: _t("Confirm Order"),
                icon: "check",
                context: { validate_analytic: true },
            };
        } else if (state === "to approve" && manager) {
            primary = { method: "button_approve", label: _t("Approve Order"), icon: "check" };
        } else if (receivable) {
            // The physical order of events: goods land before the bill does.
            // `action_view_picking` is overridden in this module to open the
            // Receipt Master page directly when there is a single incoming
            // receipt, so this is one click from confirmed to receiving.
            primary = { method: "action_view_picking", label: _t("Receive Goods"), icon: "truck" };
        } else if (billNow) {
            primary = {
                method: "action_create_invoice",
                label: _t("Create Bill"),
                icon: "invoice",
                context: { create_bill: true },
            };
        } else if (state === "cancel") {
            primary = { method: "button_draft", label: _t("Set to Draft"), icon: "back" };
        }

        const secondary = [];
        if (["draft", "sent"].includes(state)) {
            secondary.push({
                method: "action_rfq_send",
                label: state === "sent" ? _t("Re-send by Email") : _t("Send by Email"),
                icon: "mail",
                context: { send_rfq: true },
            });
        } else if (state === "purchase") {
            secondary.push({
                method: "action_rfq_send",
                label: _t("Send PO by Email"),
                icon: "mail",
                context: { send_rfq: false },
            });
        }
        secondary.push({ method: "print_quotation", label: _t("Print"), icon: "print" });

        const menu = [];
        // Anything already sitting in the topbar must not appear twice.
        const isPrimary = (method) => Boolean(primary) && primary.method === method;

        if (billable && !isPrimary("action_create_invoice")) {
            menu.push({
                method: "action_create_invoice",
                label: _t("Create Bill"),
                icon: "invoice",
                context: { create_bill: true },
            });
        }
        if (state === "purchase") {
            menu.push({ method: "button_done", label: _t("Lock order"), icon: "lock" });
        }
        if (state === "done" && manager) {
            menu.push({ method: "button_unlock", label: _t("Unlock order"), icon: "lock" });
        }
        if (this.has("invoice_count") && data.invoice_count) {
            menu.push({
                method: "action_view_invoice",
                label: _t("View bills (%s)", data.invoice_count),
                icon: "invoice",
            });
        }
        if (
            this.props.config.has_receipts &&
            data.incoming_picking_count &&
            !isPrimary("action_view_picking")
        ) {
            menu.push({
                method: "action_view_picking",
                label: _t("View receipts (%s)", data.incoming_picking_count),
                icon: "truck",
            });
        }
        if (this.props.config.can_duplicate) {
            menu.push({ method: "action_duplicate", label: _t("Duplicate order"), icon: "copy" });
        }
        if (CANCELLABLE_STATES.includes(state)) {
            menu.push({
                method: "button_cancel",
                label: _t("Cancel order"),
                icon: "close",
                danger: true,
            });
        }
        return { primary, secondary, menu };
    }

    /**
     * Save, then call the very method the standard header button would call.
     *
     * Whatever the method returns is handed to the action service: a report, a
     * mail composer or a bill list all open exactly as they do from the classic
     * form, and the page reloads once that closes.
     */
    async runAction(action) {
        this.ui.menu = false;
        if (this.ui.saving || this.isNew) {
            return;
        }
        if (this.isDirty) {
            const saved = await this.save({ silent: true });
            if (!saved) {
                return;
            }
        }
        const resId = this.record.resId;
        this.ui.saving = true;
        try {
            const result = await this.orm.call("purchase.order", action.method, [[resId]], {
                context: { ...user.context, ...(action.context || {}) },
            });
            if (result && typeof result === "object" && result.type) {
                this.action.doAction(result, { onClose: () => this.reload() });
            } else {
                await this.reload();
            }
        } finally {
            this.ui.saving = false;
        }
    }

    /** Odoo's own product catalog picker, unchanged. */
    openCatalog() {
        return this.runAction({ method: "action_add_from_catalog" });
    }

    /** pos_normal_user's "create the product and add it to this order" wizard. */
    async openQuickProduct() {
        this.ui.menu = false;
        if (this.isNew || this.ui.saving) {
            return;
        }
        if (this.isDirty) {
            const saved = await this.save({ silent: true });
            if (!saved) {
                return;
            }
        }
        const resId = this.record.resId;
        this.action.doAction(this.props.config.quick_product_action, {
            additionalContext: {
                default_order_id: resId,
                active_id: resId,
                active_model: "purchase.order",
            },
            onClose: () => this.reload(),
        });
    }

    openFullForm() {
        this.ui.menu = false;
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "purchase.order",
            res_id: this.record.resId || false,
            views: [[false, "form"]],
            target: "current",
        });
    }

    openRecord(model, resId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: model,
            res_id: resId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    /**
     * A receipt row opens the Receipt Master page, the same screen Inventory >
     * Operations > Receipts leads to, rather than the standard picking form.
     * That page reads the receipt to show from `active_id`, and only trusts it
     * when `active_model` says it really is a stock.picking - so both go in.
     */
    openReceipt(resId) {
        const receiptPage = this.props.config.receipt_page_action;
        if (!receiptPage) {
            this.openRecord("stock.picking", resId);
            return;
        }
        this.action.doAction(receiptPage, {
            additionalContext: {
                active_id: resId,
                active_ids: [resId],
                active_model: "stock.picking",
            },
        });
    }

    // -- drawers -------------------------------------------------------------

    /**
     * Drawers edit the same datapoint the grid does, so closing one only hides
     * the panel - it never discards. Pending changes stay visible in the
     * topbar's Save / Discard pair, which is the single dirty state for the
     * whole page.
     */
    openDrawer(key) {
        this.ui.drawer = key;
    }

    /**
     * Editors whose card is hidden, offered from the ⋯ menu instead.
     *
     * Taking a card off the page must not cost the buyer the only way to
     * change those fields here, so the drawer moves up into the overflow menu
     * rather than disappearing with the card.
     */
    get drawerMenu() {
        if (this.isNew) {
            return [];
        }
        const entries = [];
        for (const [key, card] of Object.entries(DRAWER_CARDS)) {
            const drawer = this.layout.drawers[key];
            if (this.showCard(card) || !drawer || !drawer.fields.length) {
                continue;
            }
            entries.push({
                key,
                label: drawer.menuLabel || drawer.title,
                icon: drawer.icon || "pencil",
            });
        }
        return entries;
    }

    openDrawerFromMenu(key) {
        this.ui.menu = false;
        this.openDrawer(key);
    }

    closeDrawer() {
        this.ui.drawer = null;
    }

    async saveDrawer() {
        const spec = this.openDrawerSpec;
        const saved = await this.save({ message: spec ? spec.saved : undefined });
        if (saved) {
            this.ui.drawer = null;
        }
    }

    get openDrawerSpec() {
        return this.layout.drawers[this.ui.drawer] || null;
    }

    // -- side panels ---------------------------------------------------------

    get receipts() {
        return (this.stats.data && this.stats.data.receipts) || [];
    }

    get bills() {
        return (this.stats.data && this.stats.data.bills) || [];
    }

    get vendorHistory() {
        return this.stats.data && this.stats.data.vendor;
    }

    get aboveCostLines() {
        return this.stats.data ? this.stats.data.above_cost_lines : 0;
    }
}

// ---------------------------------------------------------------------------
// Client action shell
// ---------------------------------------------------------------------------

export class PurchaseMasterAction extends Component {
    static template = "purchase_master.Action";
    static components = { PurchaseBoard, PurchaseOrderPage };
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            resId: this.initialResId,
            creating: false,
            spec: null,
            config: null,
        });
        onWillStart(async () => {
            const [spec, config] = await Promise.all([
                loadPurchaseMasterSpec(this.orm),
                this.orm.call("purchase.order", "get_purchase_master_config", []).catch(() => ({})),
            ]);
            this.state.spec = spec;
            this.state.config = config;
        });
    }

    get initialResId() {
        const context = (this.props.action && this.props.action.context) || {};
        return context.active_id || context.default_order_id || null;
    }

    /** True while an order page should be on screen (existing one or a draft). */
    get showOrder() {
        return Boolean(this.state.resId) || this.state.creating;
    }

    /** The resId to hand the page: an id, or `false` for a brand new order. */
    get openResId() {
        return this.state.resId || false;
    }

    select(resId) {
        this.state.creating = false;
        this.state.resId = resId;
    }

    create() {
        this.state.resId = null;
        this.state.creating = true;
    }

    back() {
        this.state.resId = null;
        this.state.creating = false;
    }
}

registry.category("actions").add("purchase_master.purchase_order", PurchaseMasterAction);
