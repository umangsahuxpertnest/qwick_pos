/** @odoo-module **/

import { Component, onWillStart, useEffect, useRef, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { Dialog } from "@web/core/dialog/dialog";
import { user } from "@web/core/user";
import { _t } from "@web/core/l10n/translation";
import { useBus, useService } from "@web/core/utils/hooks";
import { useDebounced } from "@web/core/utils/timing";
import { useModel } from "@web/model/model";
import { RelationalModel } from "@web/model/relational_model/relational_model";
import { Field } from "@web/views/fields/field";
import { formatFloat, formatMonetary } from "@web/views/fields/formatters";

import {
    BARCODE_COLUMNS,
    BARCODE_EDITOR,
    CARD_FIELDS,
    CREATE_PAGE,
    PACKAGING_COLUMNS,
    PACKAGING_EDITOR,
    QUICK_PACK_SIZES,
    SIMPLE_DRAWERS,
    loadProductMasterSpec,
    visible,
} from "./schema";

/**
 * Drawers that edit an x2many. Opening one has to put the existing lines into
 * edit mode: sub-records are created readonly by default, and Odoo's `Field`
 * renders readonly whenever the datapoint is not in edition.
 */
const DRAWER_LIST_FIELD = {
    packaging: "packaging_ids",
    barcodes: "product_barcode",
};

/** Half a cent: below this, two prices are the same price. */
const PRICE_EPSILON = 0.005;

/**
 * Props for Odoo's `Field` component.
 *
 * Passing no `fieldInfo` means `extractProps` is skipped, so anything a widget
 * needs (currency field, readonly) is handed over directly.
 *
 * @param {Object} record a Record datapoint
 * @param {Object} entry layout descriptor from schema.js
 * @param {Object} [options]
 */
function buildFieldProps(record, entry, options = {}) {
    const props = { record, name: entry.name };
    if (entry.widget) {
        props.type = entry.widget;
    }
    if (entry.currencyField && record.fields[entry.currencyField]) {
        props.currencyField = entry.currencyField;
    }
    // ImageField sizes itself from these; left off it renders the raw 1920px
    // placeholder and swallows the drawer.
    if (entry.width) {
        props.width = entry.width;
    }
    if (entry.height) {
        props.height = entry.height;
    }
    // Without a `fieldInfo`, `Field` reads readonly from its props only - it
    // never looks at the record's activeFields - so a field the server owns
    // (product.packaging `product_uom_id`, `cost`, ...) would render as an
    // editable input.
    const readonly =
        options.readonly || entry.readonly || Boolean(record.fields[entry.name]?.readonly);
    if (readonly) {
        props.readonly = true;
    }
    return props;
}

// ---------------------------------------------------------------------------
// New product page
// ---------------------------------------------------------------------------

/**
 * Creates a `product.template` - and with it, its `product.product` variant.
 *
 * It is a full page, laid out like the record page it lands on: same topbar,
 * header and cards, with the fields editable in place instead of behind an
 * edit drawer. Only the model differs - a new record built from an onchange
 * rather than a loaded one.
 *
 * Like the editor drawers, it is Odoo's own `RelationalModel` that does the
 * work, so the defaults, the onchange chain (hn_utility's Cost -> Markup % ->
 * Sale Price) and the `create()` overrides of every installed module run
 * exactly as they do on the standard product form.
 */
export class ProductCreator extends Component {
    static template = "pos_product_master.Create";
    static components = { Field };
    static props = {
        spec: Object,
        onCreated: Function,
        onCancel: Function,
        // Extra context for the create model, merged over the user's. The page
        // passes nothing; bi_pos_theme's Qwik Items picker uses it to default
        // the POS category, available_in_pos and sale_ok, so an item created
        // from the register comes back in the picker it was created from.
        context: { type: Object, optional: true },
    };
    static defaultProps = { context: {} };

    setup() {
        this.notification = useService("notification");

        // No `resId`: `RelationalModel._loadData` takes its "new record" branch
        // and builds the datapoint from an onchange call, so every server-side
        // default (category, units of measure, taxes, company) is in place
        // before the page paints.
        const model = useModel(RelationalModel, {
            config: {
                resModel: "product.template",
                resId: false,
                resIds: [],
                fields: this.props.spec.fields,
                activeFields: this.props.spec.activeFields,
                isMonoRecord: true,
                mode: "edit",
                context: { ...user.context, ...this.props.context },
            },
        });

        // Same two rules as the record page: subscribe on the raw model, then
        // wrap it in `useState` so datapoint mutations re-render.
        useBus(model.bus, "update", () => this.render(true));
        this.model = useState(model);

        this.ui = useState({ saving: false });
        this.sections = CREATE_PAGE.sections
            .map((section) => ({ ...section, fields: visible(section.fields, this.props.spec.has) }))
            .filter((section) => section.fields.length);
    }

    get record() {
        return this.model.root;
    }

    // Plain strings, like SIMPLE_DRAWERS - the layout specs in schema.js are
    // not translated.
    get title() {
        return CREATE_PAGE.title;
    }

    get subtitle() {
        return CREATE_PAGE.subtitle;
    }

    get note() {
        return CREATE_PAGE.note;
    }

    /** Header title: follows the name as it is typed, like the record page. */
    get productName() {
        return this.record.data.name || _t("New product");
    }

    /**
     * The header meta line, mirroring the record page's Ref / Barcode /
     * Category / UoM row. Values land here as they are filled in above.
     */
    get metaBits() {
        const data = this.record.data;
        const bits = [];
        const add = (name, label, value) => {
            if (this.props.spec.has(name)) {
                bits.push({ label, value: value || "—" });
            }
        };
        add("default_code", _t("Ref"), data.default_code);
        add("barcode", _t("Barcode"), data.barcode);
        add("categ_id", _t("Category"), data.categ_id && data.categ_id[1]);
        add("uom_id", _t("UoM"), data.uom_id && data.uom_id[1]);
        return bits;
    }

    fieldProps(record, entry, options = {}) {
        return buildFieldProps(record, entry, options);
    }

    async create() {
        if (this.ui.saving) {
            return;
        }
        this.ui.saving = true;
        let created = null;
        try {
            // Read the intent before saving: the record is reloaded from the
            // server afterwards, which is exactly what overwrites the flag.
            const manualPrice = this.manualPriceIntent;

            // `save()` returns false on an invalid field (and points at it
            // in place) and throws when the server rejects the create; either
            // way the page stays put with the values still typed in.
            const saved = await this.record.save();
            if (!saved) {
                return;
            }

            await this.applyManualPriceFlag(manualPrice);
            created = this.record.resId;
        } finally {
            this.ui.saving = false;
        }

        // Last, and outside the try: `onCreated` unmounts this page, so
        // nothing may touch its state afterwards.
        this.notification.add(CREATE_PAGE.saved, { type: "success" });
        this.props.onCreated(created);
    }

    /**
     * Whether this product's sale price should belong to the user rather than
     * to hn_utility's Cost x Markup % compute.
     *
     * Two ways it becomes the user's: they ticked the box, or
     * `cr_onchange_list_price` ticked it for them when they typed a price over
     * a known cost. There is a third case that neither covers - a price typed
     * while the cost is still 0, which that onchange leaves untouched - so fall
     * back to comparing the price against what `cr_compute_list_price` would
     * produce. Anything else is a number the compute would not have arrived at
     * on its own, i.e. one the user typed.
     */
    get manualPriceIntent() {
        const data = this.record.data;
        if (data.is_manual_price) {
            return true;
        }
        const cost = data.standard_price || 0;
        const markup = data.cost_markup_percentage || 0;
        const computed = cost > 0 ? cost * (1 + markup / 100) : 0;
        return Math.abs((data.list_price || 0) - computed) >= PRICE_EPSILON;
    }

    /**
     * `list_price` is a stored compute *with an inverse* (hn_utility), so the
     * mere presence of the key in the create payload runs
     * `cr_inverse_list_price`, which stamps `is_manual_price = True` on every
     * product created through a form - the standard product form included.
     * Left there, a price the user never typed would stop following the cost,
     * making the Markup % they entered in this drawer decorative from the
     * first save.
     *
     * So hand the flag back to what the page actually meant. Nothing depends
     * on `is_manual_price` (`cr_compute_list_price` depends on
     * `standard_price` and `cost_markup_percentage`), so this write recomputes
     * nothing and moves no price - it only decides who owns the price the
     * *next* time Cost or Markup % changes.
     */
    async applyManualPriceFlag(wanted) {
        if (!this.props.spec.has("is_manual_price")) {
            return;
        }
        if (this.record.data.is_manual_price === wanted) {
            return;
        }
        await this.record.update({ is_manual_price: wanted });
        await this.record.save();
    }

    /** Back to the product list; the unsaved draft goes with the model. */
    close() {
        if (this.ui.saving) {
            return;
        }
        this.props.onCancel();
    }
}

// ---------------------------------------------------------------------------
// Product picker
// ---------------------------------------------------------------------------

class ProductPicker extends Component {
    static template = "pos_product_master.Picker";
    static props = { spec: Object, onSelect: Function, onCreate: Function };

    setup() {
        this.orm = useService("orm");
        this.state = useState({ query: "", products: [], loading: true });
        this.onQueryInput = useDebounced(() => this.search(), 300);
        onWillStart(() => this.search());
    }

    async search() {
        this.state.loading = true;
        const query = this.state.query.trim();
        // Mirrors the search view bi_multi_barcode_for_product installs, so
        // scanning a secondary barcode finds the product here too.
        const domain = query
            ? [
                  "|",
                  "|",
                  "|",
                  ["name", "ilike", query],
                  ["default_code", "ilike", query],
                  ["barcode", "ilike", query],
                  ["product_barcode.barcode", "ilike", query],
              ]
            : [];
        try {
            this.state.products = await this.orm.searchRead(
                "product.template",
                domain,
                ["name", "default_code", "barcode", "categ_id", "list_price", "qty_available"],
                { limit: 80, order: "name asc" }
            );
        } catch {
            // `product_barcode` only exists when bi_multi_barcode_for_product
            // is installed; fall back to the core fields.
            this.state.products = await this.orm.searchRead(
                "product.template",
                query
                    ? [
                          "|",
                          "|",
                          ["name", "ilike", query],
                          ["default_code", "ilike", query],
                          ["barcode", "ilike", query],
                      ]
                    : [],
                ["name", "default_code", "barcode", "categ_id", "list_price", "qty_available"],
                { limit: 80, order: "name asc" }
            );
        }
        this.state.loading = false;
    }

    onInput(ev) {
        this.state.query = ev.target.value;
        this.onQueryInput();
    }
}

// ---------------------------------------------------------------------------
// Product detail page
// ---------------------------------------------------------------------------

class ProductMasterRecord extends Component {
    static template = "pos_product_master.Record";
    static components = { Field };
    static props = {
        spec: Object,
        resId: Number,
        onBack: Function,
    };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");

        // Odoo's own model layer drives the record. Every read, onchange,
        // x2many command and write goes through the same code path a standard
        // form view uses, which is what keeps the hn_utility pricing chain and
        // the packaging/barcode module logic intact.
        const model = useModel(RelationalModel, {
            config: {
                resModel: "product.template",
                resId: this.props.resId,
                resIds: [this.props.resId],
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
        useBus(model.bus, "update", () => this.render(true));

        // `useState` is what makes the datapoints reactive for this component,
        // exactly as FormController does (`useState(useModel(...))`).
        // `RelationalModel` never fires its own bus for datapoint mutations -
        // it relies on the reactivity of Record/StaticList - so without this
        // wrapper nothing re-renders when an x2many changes: `addNewRecord`
        // pushed the new packaging / barcode line into the list and it
        // stayed invisible, and `delete` left the removed line on screen.
        this.model = useState(model);

        this.ui = useState({ drawer: null, saving: false, quickQty: "", packAdding: false });
        this.stats = useState({ loaded: false, data: null });
        this.drawerBody = useRef("drawerBody");

        this.layout = this.buildLayout();

        onWillStart(() => this.loadStats());
    }

    // -- layout ------------------------------------------------------------

    buildLayout() {
        const { has, hasRelated } = this.props.spec;
        const cards = {};
        for (const [key, entries] of Object.entries(CARD_FIELDS)) {
            cards[key] = visible(entries, has);
        }

        const columnsFor = (fieldName, columns) =>
            has(fieldName) ? columns.filter((c) => hasRelated(fieldName, c.name)) : [];

        return {
            cards,
            drawers: Object.fromEntries(
                Object.entries(SIMPLE_DRAWERS).map(([key, drawer]) => [
                    key,
                    { ...drawer, fields: visible(drawer.fields, has) },
                ])
            ),
            packagingColumns: columnsFor("packaging_ids", PACKAGING_COLUMNS),
            barcodeColumns: columnsFor("product_barcode", BARCODE_COLUMNS),
            barcodeEditor: columnsFor("product_barcode", BARCODE_EDITOR),
            // Quick add needs the one field it writes; without `qty` on this
            // database the drawer falls back to hand-filled lines.
            packagingQuick: has("packaging_ids") && hasRelated("packaging_ids", "qty"),
            packagingEditor: {
                full: visible(PACKAGING_EDITOR.full, (n) => hasRelated("packaging_ids", n)),
                pairs: PACKAGING_EDITOR.pairs
                    .map((pair) => visible(pair, (n) => hasRelated("packaging_ids", n)))
                    .filter((pair) => pair.length),
                flags: visible(PACKAGING_EDITOR.flags, (n) => hasRelated("packaging_ids", n)),
            },
        };
    }

    get record() {
        return this.model.root;
    }

    has(name) {
        return this.props.spec.has(name);
    }

    // -- field rendering ---------------------------------------------------

    fieldProps(record, entry, options = {}) {
        return buildFieldProps(record, entry, options);
    }

    // -- formatting --------------------------------------------------------

    get currencyId() {
        const currency = this.record.data.currency_id;
        return currency && currency[0];
    }

    amount(value) {
        return formatMonetary(value || 0, { currencyId: this.currencyId });
    }

    quantity(value) {
        return formatFloat(value || 0, { digits: [16, 2], humanReadable: false });
    }

    percent(value) {
        return `${formatFloat(value || 0, { digits: [16, 1] })}%`;
    }

    // -- header / KPI data -------------------------------------------------

    get productName() {
        return this.record.data.name || _t("Unnamed product");
    }

    get badges() {
        const data = this.record.data;
        const badges = [];
        badges.push(
            data.active
                ? { label: _t("Active"), cls: "ok", dot: true }
                : { label: _t("Archived"), cls: "warn" }
        );
        if (this.has("available_in_pos") && data.available_in_pos) {
            badges.push({ label: _t("In POS"), cls: "info" });
        }
        if (this.has("is_ebt") && data.is_ebt) {
            badges.push({ label: _t("EBT"), cls: "info" });
        }
        if (this.has("case_size") && data.case_size) {
            badges.push({ label: _t("Case of %s", data.case_size), cls: "info" });
        }
        return badges;
    }

    get headerStats() {
        const data = this.record.data;
        const stats = [];
        if (this.has("qty_available")) {
            stats.push({ key: _t("On Hand"), value: this.quantity(data.qty_available) });
        }
        if (this.has("list_price")) {
            stats.push({ key: _t("Sale Price"), value: this.amount(data.list_price) });
        }
        if (this.has("sale_markup_percentage")) {
            stats.push({
                key: _t("Margin"),
                value: this.percent(data.sale_markup_percentage),
                tone: data.sale_markup_percentage > 0 ? "up" : "",
            });
        }
        return stats;
    }

    get kpis() {
        const data = this.record.data;
        const s = this.stats.data;
        const today = s ? s.buckets["1"] : null;
        const week = s ? s.buckets["7"] : null;

        const trend = s && s.today_trend !== null && s.today_trend !== undefined;
        return [
            {
                tone: "v",
                icon: "dollar",
                key: _t("Sales today"),
                value: this.amount(today ? today.amount : 0),
                note: trend ? `${s.today_trend > 0 ? "▲" : "▼"} ${Math.abs(s.today_trend)}%` : "",
                noteTone: trend && s.today_trend >= 0 ? "trend-up" : "trend-dn",
            },
            {
                tone: "g",
                icon: "box",
                key: _t("Units sold (7d)"),
                value: this.quantity(week ? week.qty : 0),
            },
            {
                tone: "b",
                icon: "chart",
                key: _t("Margin"),
                value: this.has("sale_markup_percentage")
                    ? this.percent(data.sale_markup_percentage)
                    : "—",
            },
            {
                tone: "a",
                icon: "alert",
                key: _t("On hand / Forecasted"),
                value: `${this.quantity(data.qty_available)} / ${this.quantity(
                    data.virtual_available
                )}`,
            },
            {
                tone: "v",
                icon: "calendar",
                key: _t("Open PO"),
                value: s ? `${s.open_po.orders}` : "0",
                note: s && s.open_po.qty ? _t("· %s units", this.quantity(s.open_po.qty)) : "",
            },
        ];
    }

    // -- data --------------------------------------------------------------

    async loadStats() {
        this.stats.loaded = false;
        try {
            this.stats.data = await this.orm.call(
                "product.template",
                "get_product_master_stats",
                [[this.props.resId]]
            );
        } catch {
            // KPIs are decoration; a failure here must not blank the page.
            this.stats.data = null;
        }
        this.stats.loaded = true;
    }

    list(fieldName) {
        return this.has(fieldName) ? this.record.data[fieldName] : null;
    }

    /**
     * `product.template.packaging_ids` is a compute/inverse that Odoo only
     * fills when the template has exactly one variant, and the multi-barcode
     * module hides its own page under the same condition. Editing either from
     * a multi-variant template would silently drop the lines, so both cards go
     * read-only instead.
     */
    get singleVariant() {
        const count = this.record.data.product_variant_count;
        return count === undefined || count <= 1;
    }

    get packagingCount() {
        const list = this.list("packaging_ids");
        return list ? list.records.length : 0;
    }

    get barcodeCount() {
        const list = this.list("product_barcode");
        return list ? list.records.length : 0;
    }

    // -- drawers -----------------------------------------------------------

    async openDrawer(key) {
        const fieldName = DRAWER_LIST_FIELD[key];
        if (fieldName && this.has(fieldName)) {
            for (const subRecord of this.record.data[fieldName].records) {
                await subRecord.switchMode("edit");
            }
        }
        this.ui.drawer = key;
    }

    async closeDrawer() {
        this.ui.drawer = null;
        await this.record.discard();
    }

    async saveDrawer(message) {
        if (this.ui.saving) {
            return;
        }
        this.ui.saving = true;
        try {
            // `save()` returns false when a field is invalid, and throws when
            // the server rejects the write (e.g. hn_utility's unique package
            // type constraint). Either way the drawer stays open.
            const saved = await this.record.save();
            if (!saved) {
                return;
            }
            this.notification.add(message, { type: "success" });
            this.ui.drawer = null;
            await this.loadStats();
        } finally {
            this.ui.saving = false;
        }
    }

    /** Non-null only for the flat field drawers (general / pricing / availability). */
    get openDrawerSpec() {
        return this.layout.drawers[this.ui.drawer] || null;
    }

    get drawerTitle() {
        const spec = this.openDrawerSpec;
        if (spec) {
            return spec.title;
        }
        return {
            packaging: _t("Manage packaging"),
            barcodes: _t("Manage barcodes"),
        }[this.ui.drawer] || "";
    }

    get drawerSubtitle() {
        const spec = this.openDrawerSpec;
        if (spec) {
            return spec.subtitle;
        }
        return {
            packaging: _t("Pick a pack size - the rest fills in"),
            barcodes: _t("One barcode per packaging"),
        }[this.ui.drawer] || "";
    }

    get drawerSavedMessage() {
        const spec = this.openDrawerSpec;
        if (spec) {
            return spec.saved;
        }
        return {
            packaging: _t("Packaging saved"),
            barcodes: _t("Barcodes saved"),
        }[this.ui.drawer] || _t("Saved");
    }

    /** Header thumbnail, served as a URL so no image field is loaded twice. */
    get imageUrl() {
        return `/web/image/product.template/${this.props.resId}/image_256`;
    }

    // -- x2many editing ----------------------------------------------------

    /**
     * Context to seed a brand new x2many line with.
     *
     * `product.template.packaging_ids` is a compute/inverse one2many with no
     * inverse field name, so - unlike `product_barcode` - the
     * list has no `relationField` and the onchange that builds a new line is
     * sent without any link to the product. The line then comes back with
     * `product_id` empty, which drags `product_uom_id` and `cost` down with it,
     * and hn_utility's markup chain computes every price against a cost of 0.
     * Seeding the variant fixes the whole chain at the source.
     *
     * `cr_show_in_pos` is seeded too: a pack size added from this page is meant
     * to be sold, so it starts ticked rather than hidden from the POS.
     */
    lineContext(fieldName) {
        if (fieldName !== "packaging_ids") {
            return null;
        }
        const context = { default_cr_show_in_pos: true };
        const variant = this.record.data.product_variant_id;
        if (variant && variant[0]) {
            context.default_product_id = variant[0];
        }
        return context;
    }

    async addLine(fieldName) {
        const params = { position: "bottom", mode: "edit" };
        const context = this.lineContext(fieldName);
        if (context) {
            params.context = context;
        }
        await this.record.data[fieldName].addNewRecord(params);
        if (fieldName === "product_barcode") {
            this.focusLastBarcode();
        }
    }

    /**
     * Put the cursor in the barcode row that was just added, so "Add a
     * barcode" is followed straight by a scan instead of a click.
     *
     * The row only exists in the DOM once Owl has patched the drawer, and that
     * patch is scheduled on an animation frame - hence the two hops: one for
     * the render the model update triggers, one to land after it.
     */
    focusLastBarcode() {
        requestAnimationFrame(() =>
            requestAnimationFrame(() => {
                const inputs = this.drawerBody.el
                    ? this.drawerBody.el.querySelectorAll(".o_pm_rep_row input")
                    : [];
                const last = inputs[inputs.length - 1];
                if (last) {
                    last.focus();
                }
            })
        );
    }

    async removeLine(fieldName, subRecord) {
        await this.record.data[fieldName].delete(subRecord);
    }

    // -- quick pack --------------------------------------------------------

    get quickPackSizes() {
        return QUICK_PACK_SIZES;
    }

    /** A bare number typed as a label - "6" yes, "case 12" and "" no. */
    labelNumber(label) {
        const match = /^\s*(\d{1,4})\s*$/.exec(label || "");
        return match ? Number(match[1]) : 0;
    }

    /**
     * Every pack size the product already carries, counting the number a line
     * *reads* as - its name or package type - and not only the quantity it
     * holds. A line named "6" that was left at one unit still occupies the
     * package type "6", and hn_utility raises on a second line that takes it
     * (`_check_unique_package_type`), so the chip has to know about it.
     */
    get packSizes() {
        const sizes = new Set();
        const list = this.list("packaging_ids");
        for (const line of list ? list.records : []) {
            const qty = Math.round(line.data.qty || 0);
            if (qty > 0) {
                sizes.add(qty);
            }
            const named =
                this.labelNumber(line.data.name) ||
                this.labelNumber(line.data.package_type_id && line.data.package_type_id[1]);
            if (named > 0) {
                sizes.add(named);
            }
        }
        return sizes;
    }

    /**
     * The mistake this drawer keeps producing: a line named "6", package type
     * "6", quantity left at 1 - so the six-pack costs and rings up as a single
     * bottle. Only flagged when a number is spelled out somewhere on the line,
     * which keeps genuine single-unit packagings quiet.
     */
    packAlert(line) {
        if ((line.data.qty || 0) > 1) {
            return null;
        }
        const meant =
            this.labelNumber(line.data.name) ||
            this.labelNumber(line.data.package_type_id && line.data.package_type_id[1]);
        return meant > 1 ? { units: meant } : null;
    }

    async applyPackUnits(line, units) {
        await line.update({ qty: units });
    }

    /**
     * The package type record named after a pack size, made if this database
     * has not got one yet. Both halves can fail on a user without rights on
     * `stock.package.type`; the pack is still worth creating without it, since
     * the type carries no pricing - only the uniqueness constraint reads it.
     */
    async packageType(label) {
        try {
            const found = await this.orm.searchRead(
                "stock.package.type",
                [["name", "=", label]],
                ["display_name"],
                { limit: 1 }
            );
            if (found.length) {
                return [found[0].id, found[0].display_name];
            }
            return await this.orm.call("stock.package.type", "name_create", [label]);
        } catch {
            return null;
        }
    }

    /**
     * Adds a whole pack from one number.
     *
     * Name, package type and quantity are the same figure on every real line in
     * this database, so typing it three times is three chances to disagree.
     * Cost follows from the quantity through hn_utility's compute, and the sale
     * price is seeded at unit price x units - without it a new line lands at
     * markup 0, i.e. selling a case at cost.
     *
     * The two updates are sequential on purpose: the quantity has to settle
     * (and its onchange bring the cost back) before a sale price is priced
     * against that cost, or the margin computes against a cost of zero.
     */
    async quickAddPack(size) {
        const units = Math.round(Number(size) || 0);
        const list = this.list("packaging_ids");
        if (!list || this.ui.packAdding) {
            return;
        }
        if (units < 2) {
            this.notification.add(_t("Enter how many units are in the pack (2 or more)."), {
                type: "warning",
            });
            return;
        }
        if (this.packSizes.has(units)) {
            this.notification.add(_t("This product already has a %s pack.", units), {
                type: "warning",
            });
            return;
        }
        this.ui.packAdding = true;
        try {
            const label = String(units);
            const packageType = this.props.spec.hasRelated("packaging_ids", "package_type_id")
                ? await this.packageType(label)
                : null;
            const line = await list.addNewRecord({
                position: "bottom",
                mode: "edit",
                context: this.lineContext("packaging_ids"),
            });
            const changes = { qty: units };
            if (line.fields.name) {
                changes.name = label;
            }
            if (packageType && line.fields.package_type_id) {
                changes.package_type_id = packageType;
            }
            await line.update(changes);

            const unitPrice = this.record.data.list_price || 0;
            if (unitPrice > 0 && line.fields.list_price) {
                // Rounded past float noise (15.03 x 6) without assuming a
                // decimal precision: this database prices to 4 places.
                await line.update({ list_price: Math.round(unitPrice * units * 10000) / 10000 });
            }
            this.ui.quickQty = "";
        } finally {
            this.ui.packAdding = false;
        }
    }

    onQuickKeydown(ev) {
        if (ev.key === "Enter") {
            ev.preventDefault();
            this.quickAddPack(this.ui.quickQty);
        }
    }

    // -- actions -----------------------------------------------------------

    async adjustStock() {
        const action = await this.orm.call(
            "product.template",
            "action_update_quantity_on_hand",
            [[this.props.resId]]
        );
        this.action.doAction(action, {
            onClose: async () => {
                await this.record.load();
                await this.loadStats();
            },
        });
    }

    openFullForm() {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "product.template",
            res_id: this.props.resId,
            views: [[false, "form"]],
            target: "current",
        });
    }
}

// ---------------------------------------------------------------------------
// Client action shell
// ---------------------------------------------------------------------------

export class ProductMasterAction extends Component {
    static template = "pos_product_master.Action";
    static components = { ProductCreator, ProductPicker, ProductMasterRecord };
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.root = useRef("root");
        this.state = useState({ resId: this.initialResId, creating: false, spec: null });
        onWillStart(async () => {
            this.state.spec = await loadProductMasterSpec(this.orm);
        });

        // `.o_pm_app` is the scroll container (product_master.scss) and it is
        // this component's root, so it outlives every page swap under it -
        // picker to record, record back to picker, create to record. Replacing
        // an element's children never resets its `scrollTop`, so without this
        // the next page opens at the offset the previous one was left at,
        // clamped to its own height: scroll the 80-row picker down to find a
        // product, click it, and the shorter record page lands at its bottom.
        useEffect(
            () => {
                if (this.root.el) {
                    this.root.el.scrollTop = 0;
                }
            },
            () => [this.state.resId, this.state.creating]
        );
    }

    get initialResId() {
        const context = (this.props.action && this.props.action.context) || {};
        return context.active_id || context.default_product_tmpl_id || null;
    }

    get createSpec() {
        return this.state.spec.create;
    }

    select(resId) {
        this.state.resId = resId;
    }

    back() {
        this.state.resId = null;
    }

    startCreate() {
        this.state.creating = true;
    }

    cancelCreate() {
        this.state.creating = false;
    }

    /** Straight onto the new product's page, where its packaging and extra
     *  barcodes are added. */
    createdProduct(resId) {
        this.state.creating = false;
        this.state.resId = resId;
    }
}

registry.category("actions").add("pos_product_master.product_master", ProductMasterAction);

// ---------------------------------------------------------------------------
// Create page as a dialog
// ---------------------------------------------------------------------------

/**
 * `ProductCreator` in a dialog, for callers that are not this page.
 *
 * No Dialog header or footer: the create page is a full page and brings its
 * own topbar with Cancel and Create product, so a second set of chrome would
 * only duplicate them. `.o_pm_app` is not decoration either - every rule in
 * product_master.scss is scoped under it, and on the page it is the client
 * action root that carries it.
 */
export class ProductCreatorDialog extends Component {
    static template = "pos_product_master.CreateDialog";
    static components = { Dialog, ProductCreator };
    static props = {
        spec: Object,
        context: { type: Object, optional: true },
        onCreated: Function,
        close: Function,
    };
    static defaultProps = { context: {} };

    async onCreated(resId) {
        // Order matters both ways. The callback is *invoked* first so that
        // everything it does synchronously - a caller flagging "this was a
        // create, not a cancel" - happens before `close()` fires the dialog
        // service's onClose, which callers use for the cancelled path. But it
        // is not awaited before closing: `ProductCreator.create()` has already
        // cleared its own `saving` flag by this point, so leaving the page
        // mounted for the length of an async callback is a second window in
        // which "Create product" can be pressed again.
        const done = this.props.onCreated(resId);
        this.props.close();
        await done;
    }
}

/**
 * Published rather than imported.
 *
 * bi_pos_theme's Qwik Items picker opens this from inside the POS, but this
 * server runs several databases from one container and this module is not
 * installed on all of them. A registry entry lets the picker use the create
 * page where it exists and fall back to its own form view where it does not,
 * without a manifest dependency that would unload the theme on the databases
 * without this module. Registering in the backend bundle too is harmless -
 * nothing reads it there yet.
 */
registry.category("product_master_components").add("creator", {
    Dialog: ProductCreatorDialog,
    loadSpec: loadProductMasterSpec,
});
