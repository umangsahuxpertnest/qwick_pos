/** @odoo-module **/

import { Component, onMounted, onWillStart, useExternalListener, useRef, useState } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { _t } from "@web/core/l10n/translation";
import {
    deserializeDateTime,
    formatDate,
    formatDateTime,
    serializeDateTime,
} from "@web/core/l10n/dates";
import { useBus, useService } from "@web/core/utils/hooks";
import { useDebounced } from "@web/core/utils/timing";
import { useModel } from "@web/model/model";
import { RelationalModel } from "@web/model/relational_model/relational_model";
import { Field } from "@web/views/fields/field";
import { formatFloat, formatMonetary } from "@web/views/fields/formatters";

import {
    HIDDEN_CARDS,
    LOCKED_MOVE_STATES,
    MOVE_COLUMNS,
    MOVE_READONLY,
    PICKING_CARDS,
    PICKING_READONLY,
    SIMPLE_DRAWERS,
    loadReceiptMasterSpec,
    visible,
} from "./schema";

/** Where the column chooser remembers its state. */
const COLUMN_PREFS_KEY = "receipt_master.columns";

/** Board page size. */
const BOARD_LIMIT = 120;

/**
 * Status chips of the board, in display order.
 *
 * "To process" leads because that is what a receiving desk actually works from,
 * but the default chip is decided by the caller: the Operations menu opens on
 * "To process", while an Inventory Overview card opens on the chip that card
 * promised (Ready, Waiting, Late, Backorders).
 *
 * "Late" carries no states of its own - it uses the domain the server built for
 * the counter, so the chip and its number always agree.
 */
const BOARD_FILTERS = [
    { key: "todo", states: ["draft", "waiting", "confirmed", "assigned"] },
    { key: "assigned", states: ["assigned"] },
    { key: "waiting", states: ["waiting", "confirmed"] },
    { key: "draft", states: ["draft"] },
    { key: "late", states: null, late: true },
    { key: "backorder", states: ["draft", "waiting", "confirmed", "assigned"], backorder: true },
    { key: "done", states: ["done"] },
    { key: "cancel", states: ["cancel"] },
    { key: "all", states: null },
];

/** Badge tone per picking state. */
const STATE_TONE = {
    draft: "neutral",
    waiting: "warn",
    confirmed: "warn",
    assigned: "info",
    done: "ok",
    cancel: "bad",
};

/** States in which a receipt still counts as work in progress. */
const OPEN_STATES = ["draft", "waiting", "confirmed", "assigned"];

/**
 * States stock's own "Late" filter looks at - `draft` deliberately excluded, so
 * a receipt nobody has confirmed yet is never flagged late. Mirrors
 * `LATE_STATES` in the python side.
 */
const LATE_STATES = ["waiting", "confirmed", "assigned"];

/**
 * Client-side twin of `_rmx_late_domain`: late states, and any of a deadline
 * issue, a passed deadline or a passed schedule - all measured against the
 * *start of today*, as stock's own filter does.
 *
 * @param {Object} data field values, either datapoints (luxon) or RPC strings
 */
function isLateData(data) {
    if (!LATE_STATES.includes(data.state)) {
        return false;
    }
    if (data.has_deadline_issue) {
        return true;
    }
    const startOfDay = luxon.DateTime.now().startOf("day");
    const passed = (value) => {
        if (!value) {
            return false;
        }
        const date = typeof value === "string" ? deserializeDateTime(value) : value;
        return date < startOfDay;
    };
    return passed(data.date_deadline) || passed(data.scheduled_date);
}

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

/** Same, but keeping the time - a receiving desk cares about the hour. */
function asDateTime(value) {
    if (!value) {
        return "—";
    }
    return formatDateTime(typeof value === "string" ? deserializeDateTime(value) : value);
}

// ---------------------------------------------------------------------------
// Receipt board
// ---------------------------------------------------------------------------

class ReceiptBoard extends Component {
    static template = "receipt_master.Board";
    static props = {
        spec: Object,
        config: Object,
        pickingTypeId: [Number, Boolean],
        initialFilter: [String, Boolean],
        onSelect: Function,
        onCreate: Function,
    };

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            query: "",
            filter: this.props.initialFilter || "todo",
            pickings: [],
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
            todo: _t("To process"),
            waiting: _t("Waiting"),
            late: _t("Late"),
            backorder: _t("Backorders"),
            all: _t("All"),
            assigned: labels.assigned || _t("Ready"),
        };
        const countFor = (filter) => {
            if (filter.key === "late") {
                return this.state.board ? this.state.board.late_count : null;
            }
            if (filter.key === "backorder") {
                return this.state.board ? this.state.board.backorder_count : null;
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
            { name: "partner_id", label: _t("Receive from") },
            { name: "origin", label: _t("Source document") },
            { name: "picking_type_id", label: _t("Operation type") },
            { name: "scheduled_date", label: _t("Scheduled") },
            { name: "date_done", label: _t("Effective") },
            { name: "user_id", label: _t("Responsible") },
            { name: "state", label: _t("Status"), badge: true },
        ].filter((column) => has(column.name));
    }

    // -- data ----------------------------------------------------------------

    get domain() {
        const filter = BOARD_FILTERS.find((f) => f.key === this.state.filter) || BOARD_FILTERS[0];
        const domain = [["picking_type_code", "=", "incoming"]];
        if (this.props.pickingTypeId) {
            domain.push(["picking_type_id", "=", this.props.pickingTypeId]);
        }
        if (filter.states) {
            domain.push(["state", "in", filter.states]);
        }
        if (filter.backorder) {
            domain.push(["backorder_id", "!=", false]);
        }
        if (filter.late) {
            // Prefer the server's own definition so the chip matches its count;
            // fall back to the date test alone if the board call failed.
            const late = this.state.board && this.state.board.late_domain;
            if (late) {
                domain.push(...late);
            } else {
                domain.push(["state", "in", LATE_STATES]);
                domain.push([
                    "scheduled_date",
                    "<",
                    serializeDateTime(luxon.DateTime.now().startOf("day")),
                ]);
            }
        }
        const query = this.state.query.trim();
        if (query) {
            domain.push(
                "|",
                "|",
                ["name", "ilike", query],
                ["partner_id", "ilike", query],
                ["origin", "ilike", query]
            );
        }
        return domain;
    }

    async search() {
        this.state.loading = true;
        // `date_deadline` / `has_deadline_issue` are not columns; they are what
        // the late test reads, so they have to come back with the row.
        const names = this.columns
            .map((column) => column.name)
            .concat(["backorder_id", "date_deadline", "has_deadline_issue"]);
        const fields = names.filter((name, index) => names.indexOf(name) === index);
        try {
            this.state.pickings = await this.orm.searchRead("stock.picking", this.domain, fields, {
                limit: BOARD_LIMIT,
                order: "scheduled_date desc, id desc",
            });
        } catch {
            this.state.pickings = [];
        }
        this.state.loading = false;
    }

    async loadBoard() {
        try {
            this.state.board = await this.orm.call(
                "stock.picking",
                "get_receipt_master_board",
                [this.props.pickingTypeId || null]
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
        return [
            {
                tone: "v",
                icon: "truck",
                key: _t("To process"),
                value: board ? `${board.todo_count}` : "—",
                note: board ? _t("· %s ready", board.ready_count) : "",
            },
            {
                tone: "a",
                icon: "alert",
                key: _t("Late"),
                value: board ? `${board.late_count}` : "—",
                note: _t("past scheduled date"),
                noteTone: board && board.late_count ? "trend-dn" : "",
            },
            {
                tone: "b",
                icon: "note",
                key: _t("Draft"),
                value: board ? `${board.draft_count}` : "—",
                note: _t("not confirmed yet"),
            },
            {
                tone: "a",
                icon: "history",
                key: _t("Backorders"),
                value: board ? `${board.backorder_count}` : "—",
                note: _t("open, partly received"),
            },
            {
                tone: "g",
                icon: "box",
                key: _t("Received this month"),
                value: board ? `${board.month.count}` : "—",
                note: board ? _t("· %s units", this.quantity(board.month.units)) : "",
            },
        ];
    }

    // -- formatting ----------------------------------------------------------

    quantity(value) {
        return formatFloat(value || 0, { digits: [16, 2], humanReadable: false });
    }

    cell(picking, column) {
        const value = picking[column.name];
        switch (column.name) {
            case "scheduled_date":
                return asDateTime(value);
            case "date_done":
                return asDate(value);
            case "partner_id":
            case "user_id":
            case "picking_type_id":
                return value ? value[1] : "—";
            default:
                return value || "—";
        }
    }

    badge(picking, column) {
        const value = picking[column.name];
        if (!value) {
            return null;
        }
        return {
            label: this.label(column.name, value),
            tone: STATE_TONE[value] || "neutral",
        };
    }

    label(fieldName, value) {
        const definition = this.props.spec.fields[fieldName];
        const entry = ((definition && definition.selection) || []).find(
            (option) => option[0] === value
        );
        return entry ? entry[1] : value;
    }

    /** Mirrors `_rmx_late_domain`. */
    isLate(picking) {
        return isLateData(picking);
    }
}

// ---------------------------------------------------------------------------
// Receipt page
// ---------------------------------------------------------------------------

class ReceiptPage extends Component {
    static template = "receipt_master.Receipt";
    static components = { Field };
    static props = {
        spec: Object,
        config: Object,
        context: Object,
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
        // form view uses, which is what keeps stock's move computes - and the
        // `button_validate` override cr_last_purchase_price hangs off it -
        // intact.
        const model = useModel(RelationalModel, {
            config: {
                resModel: "stock.picking",
                resId: this.props.resId || false,
                resIds: this.props.resId ? [this.props.resId] : [],
                fields: this.props.spec.fields,
                activeFields: this.props.spec.activeFields,
                isMonoRecord: true,
                mode: "edit",
                context: { ...user.context, ...this.props.context },
            },
        });

        // Subscribe on the *raw* model: `bus` is an EventBus, and calling
        // addEventListener through a reactive proxy trips its internal slot
        // check.
        useBus(model.bus, "update", () => {
            this.syncMoveModes();
            this.render(true);
        });

        // `useState` is what makes the datapoints reactive for this component,
        // exactly as FormController does (`useState(useModel(...))`).
        // `RelationalModel` never fires its own bus for datapoint mutations - it
        // relies on the reactivity of Record/StaticList - so without this
        // wrapper nothing re-renders when a move changes: `addNewRecord` pushed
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

        // Scanning state. `codes` is the barcode map for this receipt, `last`
        // the confirmation line under the field and `unmatched` the tray of
        // beeps that hit nothing - which must be visible, because a scan that
        // vanishes silently is how stock goes wrong.
        this.scan = useState({ codes: {}, last: null, unmatched: [] });
        this.scanInput = useRef("scanInput");

        this.layout = this.buildLayout();

        // Close the popovers on any outside click. Both togglers and both
        // panels stop propagation, so this only ever sees real outside clicks.
        useExternalListener(window, "click", () => {
            this.ui.menu = false;
            this.ui.colMenu = false;
        });

        onWillStart(() => Promise.all([this.loadStats(), this.loadBarcodes()]));

        // Putting the saved moves into edit mode has to happen here, not in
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
        onMounted(() => {
            this.syncMoveModes();
            this.focusScan();
        });
    }

    // -- layout --------------------------------------------------------------

    buildLayout() {
        const { has, hasMove } = this.props.spec;
        const config = this.props.config;
        const cards = {};
        for (const [key, entries] of Object.entries(PICKING_CARDS)) {
            cards[key] = visible(entries, has, config);
        }
        return {
            cards,
            drawers: Object.fromEntries(
                Object.entries(SIMPLE_DRAWERS).map(([key, drawer]) => [
                    key,
                    { ...drawer, fields: visible(drawer.fields, has, config) },
                ])
            ),
            allColumns: MOVE_COLUMNS.filter(
                (column) =>
                    // A virtual column has no field behind it, so it must skip
                    // the `fields_get()` intersection the real ones go through.
                    (column.virtual || hasMove(column.name)) &&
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
     * Whether a "Receipt management" card is switched on - see `HIDDEN_CARDS`.
     */
    showCard(name) {
        return !HIDDEN_CARDS.has(name);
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
        // (state, product_qty, move_lines_count, ...) would render as an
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
        const rule = PICKING_READONLY[entry.name];
        return Boolean(rule && rule(this.record));
    }

    // -- formatting ----------------------------------------------------------

    get currencyId() {
        return (
            (this.stats.data && this.stats.data.company_currency_id) ||
            this.props.config.company_currency_id
        );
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

    dateTime(value) {
        return asDateTime(value);
    }

    label(fieldName, value) {
        const definition = this.props.spec.fields[fieldName];
        const entry = ((definition && definition.selection) || []).find(
            (option) => option[0] === value
        );
        return entry ? entry[1] : value;
    }

    // -- header --------------------------------------------------------------

    get receiptName() {
        const name = this.record.data.name;
        return !name || name === "New" ? _t("New receipt") : name;
    }

    get state() {
        return this.record.data.state;
    }

    get isIncoming() {
        // A brand new record has no picking type yet; the page only ever serves
        // receipts, so treat "unknown" as incoming.
        return (this.record.data.picking_type_code || "incoming") === "incoming";
    }

    get isNew() {
        return this.record.isNew;
    }

    get isDirty() {
        return Boolean(this.record.dirty);
    }

    get vendorName() {
        const partner = this.record.data.partner_id;
        return partner ? partner[1] : _t("No contact yet");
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
        if (this.has("backorder_id") && data.backorder_id) {
            badges.push({ label: _t("Backorder"), tone: "warn" });
        }
        if (this.isLate) {
            badges.push({ label: _t("Late"), tone: "bad" });
        }
        if (this.has("is_locked") && data.is_locked && data.state === "done") {
            badges.push({ label: _t("Locked"), tone: "neutral" });
        }
        return badges;
    }

    /** Mirrors `_rmx_late_domain`. */
    get isLate() {
        return isLateData(this.record.data);
    }

    /**
     * The status rail, mirroring the form's `statusbar_visible`: a receipt goes
     * Draft -> Ready -> Done, and the two waiting states only appear while the
     * receipt is actually sitting in one of them.
     */
    get steps() {
        const labels = this.props.spec.stateLabels;
        const flow = this.isIncoming ? ["draft", "assigned", "done"] : ["draft", "confirmed", "assigned", "done"];
        if (this.isIncoming && ["waiting", "confirmed"].includes(this.state)) {
            flow.splice(1, 0, this.state);
        } else if (!this.isIncoming && this.state === "waiting") {
            flow.splice(1, 0, "waiting");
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
        const stats = [
            { key: _t("Demand"), value: this.quantity(this.totals.demand) },
        ];
        if (this.state !== "draft") {
            stats.push({
                key: _t("Received"),
                value: this.quantity(this.totals.received),
                tone: "big",
            });
        }
        return stats;
    }

    get kpis() {
        const totals = this.totals;
        const share = totals.demand
            ? Math.round((totals.received / totals.demand) * 100)
            : null;
        const data = this.record.data;

        return [
            {
                tone: "v",
                icon: "box",
                key: _t("Lines"),
                value: `${this.productMoves.length}`,
                note: this.duplicateCount
                    ? _t("· %s duplicated", this.duplicateCount)
                    : _t("· %s units demanded", this.quantity(totals.demand)),
                noteTone: this.duplicateCount ? "trend-dn" : "",
            },
            {
                tone: "b",
                icon: "truck",
                key: _t("Received"),
                value: this.state === "draft" ? "—" : this.quantity(totals.received),
                // `_t` substitutes %s and nothing else - it does not unescape
                // `%%` - so the percent sign is part of the argument.
                note:
                    share === null || this.state === "draft"
                        ? ""
                        : _t("· %s of demand", `${share}%`),
            },
            {
                tone: "g",
                icon: "dollar",
                key: _t("Receipt value"),
                value: totals.value ? this.amount(totals.value) : "—",
                note: totals.value ? _t("· at cost price") : _t("· priced on validation"),
            },
            {
                tone: "a",
                icon: "calendar",
                key: _t("Scheduled"),
                value: this.has("scheduled_date") ? this.date(data.scheduled_date) : "—",
                note: this.isLate ? _t("· overdue") : "",
                noteTone: this.isLate ? "trend-dn" : "",
            },
            {
                tone: "v",
                icon: "check",
                key: _t("Effective"),
                value: this.has("date_done") && data.date_done ? this.date(data.date_done) : "—",
                note: this.state === "done" ? _t("· validated") : _t("· not received yet"),
            },
        ];
    }

    // -- the operations grid -------------------------------------------------

    get moveList() {
        // `record` is undefined until the model's own onWillStart resolves, and
        // the bus handler can fire against a half-built component.
        const record = this.record;
        if (!record || !this.has("move_ids_without_package")) {
            return null;
        }
        return record.data.move_ids_without_package;
    }

    get moves() {
        const list = this.moveList;
        return list ? list.records : [];
    }

    get productMoves() {
        return this.moves.filter((move) => move.data.product_id);
    }

    /**
     * Demand, received and value, straight off the datapoints.
     *
     * Deliberately not a server aggregate: computed here it stays live while
     * you type, so the footer moves with the grid instead of freezing until the
     * next save. `updated_price` wins over `product_cost` because that is the
     * price cr_last_purchase_price actually pushes onto the product.
     */
    get totals() {
        const totals = { demand: 0, received: 0, value: 0 };
        for (const move of this.moves) {
            const data = move.data;
            totals.demand += data.product_uom_qty || 0;
            totals.received += data.quantity || 0;
            const price = data.updated_price || data.product_cost || 0;
            totals.value += (data.quantity || 0) * price;
        }
        totals.demand = Math.round(totals.demand * 100) / 100;
        totals.received = Math.round(totals.received * 100) / 100;
        return totals;
    }

    /**
     * Products that appear on more than one line.
     *
     * A duplicated product on a receipt is nearly always a scanning slip, and
     * it is invisible on a long grid - so the page flags the rows and puts a
     * count on the card header.
     */
    get duplicateProductIds() {
        const seen = new Map();
        for (const move of this.productMoves) {
            const id = move.data.product_id[0];
            seen.set(id, (seen.get(id) || 0) + 1);
        }
        return new Set([...seen.entries()].filter(([, count]) => count > 1).map(([id]) => id));
    }

    get duplicateCount() {
        return this.duplicateProductIds.size;
    }

    isDuplicate(move) {
        return Boolean(
            move.data.product_id && this.duplicateProductIds.has(move.data.product_id[0])
        );
    }

    /** Moves are frozen once the receipt is cancelled, or validated and locked. */
    get movesLocked() {
        const data = this.record.data;
        return (
            LOCKED_MOVE_STATES.includes(data.state) ||
            (data.state === "done" && data.is_locked)
        );
    }

    get columns() {
        return this.layout.allColumns.filter((column) => {
            if (column.notStates && column.notStates.includes(this.state)) {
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

    cellReadonly(move, column) {
        if (this.movesLocked || column.readonly) {
            return true;
        }
        const rule = MOVE_READONLY[column.name];
        return Boolean(rule && rule(move, this.record));
    }

    /** Amber when less arrived than was ordered, red when more did. */
    cellTone(move, column) {
        if (column.tone !== "qty" || this.state === "draft") {
            return "";
        }
        const demand = move.data.product_uom_qty || 0;
        const received = move.data.quantity || 0;
        if (!demand || received === demand) {
            return "";
        }
        return received > demand ? "neg" : "warn";
    }

    /**
     * Put every move into edit mode.
     *
     * Sub-records of an x2many are created readonly (`static_list.js` defaults
     * their config mode to "readonly") and `Field` forces `readonly` whenever
     * the datapoint is not in edition, so an inline-editable grid has to flip
     * them itself. The re-entrancy guard matters: `switchMode` notifies the
     * model, which lands back here through the bus.
     */
    async syncMoveModes() {
        const list = this.moveList;
        if (!list || this._syncingModes) {
            return;
        }
        const wanted = this.movesLocked ? "readonly" : "edit";
        const stale = list.records.filter((move) => move.isInEdition !== (wanted === "edit"));
        if (!stale.length) {
            return;
        }
        this._syncingModes = true;
        try {
            // Fired together rather than awaited one by one: each `switchMode`
            // queues on the model mutex and notifies, so a sequential loop over
            // a fifty-line receipt would mean fifty round trips and fifty
            // re-renders before the grid becomes usable.
            await Promise.all(stale.map((move) => move.switchMode(wanted)));
        } finally {
            this._syncingModes = false;
        }
    }

    /**
     * Context defaults a new move needs, copied from the standard form's
     * `move_ids_without_package` context. Without them the onchange has no
     * picking, no locations and no operation type to work from, and the line
     * lands on the wrong warehouse.
     */
    get newMoveContext() {
        const data = this.record.data;
        const context = { picking_type_code: data.picking_type_code };
        const many2one = {
            default_picking_type_id: data.picking_type_id,
            default_location_id: data.location_id,
            default_location_dest_id: data.location_dest_id,
            default_company_id: data.company_id,
            default_partner_id: data.partner_id,
        };
        for (const [key, value] of Object.entries(many2one)) {
            if (value) {
                context[key] = value[0];
            }
        }
        if (this.record.resId) {
            context.default_picking_id = this.record.resId;
        }
        if (data.scheduled_date) {
            context.default_date = serializeDateTime(data.scheduled_date);
        }
        if (data.date_deadline) {
            context.default_date_deadline = serializeDateTime(data.date_deadline);
        }
        return context;
    }

    async addMove() {
        await this.moveList.addNewRecord({
            position: "bottom",
            mode: "edit",
            context: this.newMoveContext,
        });
    }

    async removeMove(move) {
        await this.moveList.delete(move);
    }

    /**
     * Copy the demand into the received quantity on every editable line.
     *
     * Nothing new happens here - it is the same `quantity` field the grid
     * exposes, written through the same datapoint - it just saves a receiving
     * clerk from retyping thirty numbers that already match the order.
     */
    async fillReceivedFromDemand() {
        if (this.movesLocked || this.state === "draft" || this.ui.saving) {
            return;
        }
        const stale = this.moves.filter(
            (move) =>
                move.data.is_quantity_done_editable &&
                (move.data.quantity || 0) !== (move.data.product_uom_qty || 0)
        );
        if (!stale.length) {
            this.notification.add(_t("Every line already matches its demand."), {
                type: "info",
            });
            return;
        }
        this.ui.saving = true;
        try {
            // Sequential on purpose: each update rides the model mutex and
            // fires stock's own onchange, and firing thirty of them at once
            // makes the later ones overwrite each other's results.
            for (const move of stale) {
                await move.update({ quantity: move.data.product_uom_qty });
            }
        } finally {
            this.ui.saving = false;
        }
        this.notification.add(_t("%s lines set to their demand.", stale.length), {
            type: "success",
        });
    }

    // -- scanning ------------------------------------------------------------

    /**
     * Barcode -> {product_id, name, qty, kind} for the products on this
     * receipt.
     *
     * Fetched once per record rather than once per beep: a receiving desk
     * scans the same twenty products over and over, and a server round trip
     * between the beep and the number moving is exactly what makes a scanning
     * workflow feel broken.
     */
    async loadBarcodes() {
        if (!this.props.resId) {
            this.scan.codes = {};
            return;
        }
        try {
            this.scan.codes = await this.orm.call(
                "stock.picking",
                "get_receipt_master_barcodes",
                [[this.props.resId]]
            );
        } catch {
            // Scanning is an accelerator, not the only way in: if the map
            // cannot be built the grid is still perfectly usable by hand.
            this.scan.codes = {};
        }
    }

    /**
     * Scanning writes `quantity`, and stock only lets you touch that once the
     * receipt has been confirmed - the same rule "Receive all" already obeys.
     */
    get scanEnabled() {
        // `record` is undefined until the model's own onWillStart resolves, and
        // both `movesLocked` and `state` read straight off it.
        if (!this.props.resId || !this.record) {
            return false;
        }
        return !this.movesLocked && this.state !== "draft";
    }

    /** Received as a percentage of demand, for the scan meter. */
    get receivedShare() {
        const totals = this.totals;
        if (!totals.demand) {
            return 0;
        }
        return Math.min(100, Math.round((totals.received / totals.demand) * 100));
    }

    focusScan() {
        if (this.scanEnabled && this.scanInput.el) {
            this.scanInput.el.focus();
        }
    }

    /**
     * A hardware scanner types the digits and then sends Enter, so Enter is
     * the whole interaction - there is no button to press between cases.
     */
    onScanKeydown(ev) {
        if (ev.key !== "Enter") {
            return;
        }
        ev.preventDefault();
        const code = ev.target.value;
        ev.target.value = "";
        this.applyScan(code);
    }

    /**
     * Book one scan.
     *
     * The quantity written is whatever that barcode stands for - one bottle
     * for a unit code, a full case for a packaging code - added to what the
     * line already holds, through the same `quantity` datapoint the grid
     * edits. Over-receiving is deliberately allowed: the variance column is
     * there to show it, and refusing the scan would only send the clerk to a
     * paper note.
     */
    async applyScan(raw) {
        const code = (raw || "").trim();
        if (!code || this.ui.saving) {
            return;
        }
        if (!this.scanEnabled) {
            this.notification.add(
                _t("Confirm the receipt before scanning goods in."),
                { type: "warning" }
            );
            return;
        }

        const entry = this.scan.codes[code];
        if (!entry) {
            this.noteUnmatched(code, _t("No product on this receipt carries this barcode."));
            return;
        }

        // A product can sit on more than one line - a split delivery, or a
        // duplicate. Fill the first line that still has room so a scan never
        // pushes one line over while another stays empty.
        const candidates = this.moves.filter(
            (move) => move.data.product_id && move.data.product_id[0] === entry.product_id
        );
        const target =
            candidates.find(
                (move) => (move.data.quantity || 0) < (move.data.product_uom_qty || 0)
            ) || candidates[0];

        if (!target) {
            this.noteUnmatched(code, _t("%s is not on this receipt.", entry.name));
            return;
        }
        if (!target.data.is_quantity_done_editable) {
            this.noteUnmatched(code, _t("%s cannot be received on this line.", entry.name));
            return;
        }

        this.ui.saving = true;
        try {
            await target.update({ quantity: (target.data.quantity || 0) + entry.qty });
        } finally {
            this.ui.saving = false;
        }

        this.scan.last = {
            name: entry.name,
            qty: entry.qty,
            pack: entry.kind === "pack",
            received: target.data.quantity || 0,
            demand: target.data.product_uom_qty || 0,
        };
        this.focusScan();
    }

    /** Park a beep that hit nothing where the clerk can see and act on it. */
    noteUnmatched(code, reason) {
        this.scan.last = null;
        const existing = this.scan.unmatched.find((row) => row.code === code);
        if (existing) {
            existing.count += 1;
        } else {
            this.scan.unmatched.push({ code, reason, count: 1 });
        }
        this.focusScan();
    }

    dismissUnmatched(code) {
        this.scan.unmatched = this.scan.unmatched.filter((row) => row.code !== code);
    }

    /**
     * Open the product catalog on the unknown code, so an unrecognised beep
     * ends in a line rather than on a sticky note.
     */
    async addUnmatched(row) {
        this.dismissUnmatched(row.code);
        await this.addMove();
    }

    // -- variance ------------------------------------------------------------

    /** Received minus demand. Null while the receipt is still a draft. */
    variance(move) {
        if (this.state === "draft") {
            return null;
        }
        const demand = move.data.product_uom_qty || 0;
        const received = move.data.quantity || 0;
        return Math.round((received - demand) * 100) / 100;
    }

    varianceTone(move) {
        const value = this.variance(move);
        if (value === null) {
            return "";
        }
        if (!(move.data.quantity || 0) && (move.data.product_uom_qty || 0)) {
            return "none";
        }
        if (!value) {
            return "zero";
        }
        return value < 0 ? "short" : "over";
    }

    varianceLabel(move) {
        const value = this.variance(move);
        if (value === null) {
            return "";
        }
        if (!(move.data.quantity || 0) && (move.data.product_uom_qty || 0)) {
            return _t("not received");
        }
        if (!value) {
            return "—";
        }
        return (value > 0 ? "+" : "") + this.quantity(value);
    }

    /**
     * How this delivery differs from what was ordered, in the four buckets a
     * receiving clerk reads down the phone to the distributor: matched, short,
     * over-shipped, and never scanned at all.
     */
    get discrepancy() {
        const buckets = {
            matched: 0,
            short: 0,
            shortUnits: 0,
            over: 0,
            overUnits: 0,
            missing: 0,
            missingUnits: 0,
        };
        for (const move of this.productMoves) {
            const demand = move.data.product_uom_qty || 0;
            const received = move.data.quantity || 0;
            const diff = received - demand;
            if (!received && demand) {
                buckets.missing += 1;
                buckets.missingUnits += demand;
            } else if (!diff) {
                buckets.matched += 1;
            } else if (diff < 0) {
                buckets.short += 1;
                buckets.shortUnits += -diff;
            } else {
                buckets.over += 1;
                buckets.overUnits += diff;
            }
        }
        return buckets;
    }

    get discrepancyCount() {
        const buckets = this.discrepancy;
        return buckets.short + buckets.over + buckets.missing;
    }

    /** The summary only means anything once quantities are in play. */
    get showDiscrepancy() {
        return this.state !== "draft" && this.productMoves.length > 0;
    }

    // -- data ----------------------------------------------------------------

    async loadStats() {
        if (!this.props.resId) {
            this.stats.loaded = true;
            this.stats.data = null;
            return;
        }
        this.stats.loaded = false;
        try {
            this.stats.data = await this.orm.call(
                "stock.picking",
                "get_receipt_master_stats",
                [[this.props.resId]]
            );
        } catch {
            // Vendor history and backorders are decoration; a failure here must
            // not blank the page.
            this.stats.data = null;
        }
        this.stats.loaded = true;
    }

    async reload() {
        await this.record.load();
        // A load rebuilds the move datapoints, and they come back readonly.
        await this.syncMoveModes();
        // The barcode map is keyed on the products currently on the receipt,
        // so it has to be rebuilt whenever those change.
        await Promise.all([this.loadStats(), this.loadBarcodes()]);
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
            // the server rejects the write (a UserError on validate, a move
            // constraint, ...). Either way we stay on the page.
            const saved = await this.record.save();
            if (!saved) {
                return false;
            }
            // Saving re-reads the record, so the moves are readonly again.
            await this.syncMoveModes();
            if (!options.silent) {
                this.notification.add(options.message || _t("Receipt saved"), {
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
        await this.syncMoveModes();
    }

    // -- workflow ------------------------------------------------------------

    /**
     * Buttons of the standard header and its cog, in the same states.
     *
     * `method` entries are `stock.picking` methods called over RPC; `action`
     * entries are the two act_window / report xmlids the standard header binds
     * (Return and the delivery slip), opened through the action service with
     * the same `active_id` context a header button would pass.
     */
    get actions() {
        const empty = { primary: null, secondary: [], menu: [] };
        if (this.isNew) {
            return empty;
        }
        const data = this.record.data;
        const state = data.state;
        const config = this.props.config;
        const resId = this.record.resId;

        let primary = null;
        if (state === "draft") {
            primary = { method: "action_confirm", label: _t("Mark as Todo"), icon: "check" };
        } else if (["waiting", "confirmed", "assigned"].includes(state)) {
            primary = { method: "button_validate", label: _t("Validate"), icon: "check" };
        }

        const secondary = [];
        if (this.has("show_check_availability") && data.show_check_availability) {
            secondary.push({
                method: "action_assign",
                label: _t("Check Availability"),
                icon: "search",
            });
        }
        if (state === "assigned") {
            secondary.push({ method: "do_print_picking", label: _t("Print"), icon: "print" });
        }
        if (state === "done") {
            if (config.delivery_report) {
                secondary.push({ action: config.delivery_report, label: _t("Print"), icon: "print" });
            }
            if (config.return_action) {
                secondary.push({ action: config.return_action, label: _t("Return"), icon: "back" });
            }
        }

        const menu = [];
        const reservable = ["waiting", "confirmed", "assigned"].includes(state);
        if (reservable) {
            menu.push({ method: "do_unreserve", label: _t("Unreserve"), icon: "close" });
        }
        if (config.can_split && reservable) {
            menu.push({
                method: "action_split_transfer",
                label: _t("Split transfer"),
                icon: "columns",
            });
        }
        if (config.has_packages && !["draft", "done", "cancel"].includes(state)) {
            menu.push({ method: "action_put_in_pack", label: _t("Put in pack"), icon: "box" });
        }
        if (!["draft", "cancel"].includes(state)) {
            menu.push({ method: "button_scrap", label: _t("Scrap products"), icon: "trash" });
        }
        if (config.has_reception_report && this.has("show_allocation") && data.show_allocation) {
            menu.push({
                method: "action_view_reception_report",
                label: _t("Allocation"),
                icon: "note",
                context: { default_picking_ids: [resId] },
            });
        }
        if (this.has("has_scrap_move") && data.has_scrap_move) {
            menu.push({ method: "action_see_move_scrap", label: _t("View scraps"), icon: "trash" });
        }
        if (this.has("has_packages") && data.has_packages) {
            menu.push({ method: "action_see_packages", label: _t("View packages"), icon: "box" });
        }
        if (this.has("return_count") && data.return_count) {
            menu.push({
                method: "action_see_returns",
                label: _t("View returns (%s)", data.return_count),
                icon: "back",
            });
        }
        if (config.can_lock && !["draft", "cancel"].includes(state)) {
            menu.push({
                method: "action_toggle_is_locked",
                label: data.is_locked ? _t("Unlock receipt") : _t("Lock receipt"),
                icon: "lock",
            });
        }
        if (OPEN_STATES.includes(state)) {
            menu.push({
                method: "action_cancel",
                label: _t("Cancel receipt"),
                icon: "close",
                danger: true,
            });
        }
        return { primary, secondary, menu };
    }

    /**
     * Save, then call the very method (or open the very action) the standard
     * header button would.
     *
     * Whatever a method returns is handed to the action service: the backorder
     * wizard, the immediate-transfer dialog, a scrap form or a package list all
     * open exactly as they do from the classic form, and the page reloads once
     * that closes.
     */
    async runAction(entry) {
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
            if (entry.action) {
                await this.action.doAction(entry.action, {
                    additionalContext: {
                        active_id: resId,
                        active_ids: [resId],
                        active_model: "stock.picking",
                    },
                    onClose: () => this.reload(),
                });
                return;
            }
            const result = await this.orm.call("stock.picking", entry.method, [[resId]], {
                context: { ...user.context, ...(entry.context || {}) },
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

    openFullForm() {
        this.ui.menu = false;
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "stock.picking",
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

    get purchase() {
        return (this.stats.data && this.stats.data.purchase) || null;
    }

    get vendorHistory() {
        return (this.stats.data && this.stats.data.vendor) || null;
    }

    get backorderOf() {
        return (this.stats.data && this.stats.data.backorder_of) || null;
    }

    get backorders() {
        return (this.stats.data && this.stats.data.backorders) || [];
    }

    get returns() {
        return (this.stats.data && this.stats.data.returns) || [];
    }

    get hasRelated() {
        return Boolean(this.backorderOf) || this.backorders.length > 0 || this.returns.length > 0;
    }
}

// ---------------------------------------------------------------------------
// Client action shell
// ---------------------------------------------------------------------------

export class ReceiptMasterAction extends Component {
    static template = "receipt_master.Action";
    static components = { ReceiptBoard, ReceiptPage };
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            resId: this.initialResId,
            creating: this.initialCreating,
            spec: null,
            config: null,
        });
        onWillStart(async () => {
            const [spec, config] = await Promise.all([
                loadReceiptMasterSpec(this.orm),
                this.orm.call("stock.picking", "get_receipt_master_config", []).catch(() => ({})),
            ]);
            this.state.spec = spec;
            this.state.config = config;
        });
    }

    get actionContext() {
        return (this.props.action && this.props.action.context) || {};
    }

    /**
     * The receipt to open straight away, when the page was reached from a
     * record rather than from a menu.
     *
     * `active_id` alone is not enough to go on. Clicking a button on a record
     * makes `doActionButton` stamp that record's `active_id` / `active_model`
     * onto whatever action the button returns - so the Inventory Overview's
     * *Receipts* card, whose button lives on a `stock.picking.type`, arrives
     * here carrying the **picking type's** id. Taken at face value that opened
     * a random unrelated receipt (picking type 1 -> picking 1). Only trust
     * `active_id` when it is a stock.picking.
     */
    get initialResId() {
        const context = this.actionContext;
        if (context.active_model && context.active_model !== "stock.picking") {
            return null;
        }
        return context.active_id || null;
    }

    /**
     * Open straight into a brand new receipt instead of the board.
     *
     * Set by a caller that has already decided the user wants to receive
     * something with no source document - today that is the "Receive without a
     * Purchase Order" button on the Purchase Receipts page, which would
     * otherwise land the user on this board to press New. Nothing else sets
     * the flag, and an existing `active_id` always wins, so every entry point
     * that worked before is untouched.
     */
    get initialCreating() {
        return Boolean(this.actionContext.receipt_master_new) && !this.initialResId;
    }

    /**
     * The operation type the Inventory Overview card came from, if any. Left
     * false when the page is opened from the Operations menu, which lists every
     * incoming type.
     */
    get pickingTypeId() {
        return this.actionContext.default_picking_type_id || false;
    }

    get initialFilter() {
        return this.actionContext.receipt_master_filter || false;
    }

    /**
     * Context handed to the record.
     *
     * `restricted_picking_type_code` is what `stock.picking`'s own
     * `_default_picking_type_id` reads to pick an operation type for a brand
     * new transfer; it is on the standard Receipts action for the same reason.
     * Without it a new receipt opens with no operation type, and since the
     * source and destination locations and the shipping policy are all computed
     * from it, Save comes back with four "Invalid fields" at once.
     */
    get recordContext() {
        const context = { restricted_picking_type_code: "incoming" };
        if (this.pickingTypeId) {
            context.default_picking_type_id = this.pickingTypeId;
        }
        return context;
    }

    /** True while a receipt page should be on screen (existing one or a draft). */
    get showReceipt() {
        return Boolean(this.state.resId) || this.state.creating;
    }

    /** The resId to hand the page: an id, or `false` for a brand new receipt. */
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

registry.category("actions").add("receipt_master.stock_picking", ReceiptMasterAction);
