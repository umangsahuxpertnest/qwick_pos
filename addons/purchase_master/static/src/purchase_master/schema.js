/** @odoo-module **/

import { makeActiveField } from "@web/model/relational_model/utils";

/**
 * Declarative description of the Purchase Master page.
 *
 * Every name below must already exist on this database - this module adds no
 * fields. Names are intersected with `fields_get()` at load time, so a card or
 * a grid column simply drops the rows whose module is not installed instead of
 * blowing up. That is why optional, module-provided fields (packaging_price,
 * product_cost, on_hand_quantity, receipt_status, ...) can sit in the same list
 * as core ones.
 */

// ---------------------------------------------------------------------------
// Field candidates, per model
// ---------------------------------------------------------------------------

export const ORDER_FIELDS = [
    // identity
    "name",
    "priority",
    "state",
    "partner_id",
    "partner_ref",
    "origin",
    "user_id",
    "company_id",
    "currency_id",
    "company_currency_id",
    // dates
    "date_order",
    "date_approve",
    "date_planned",
    "effective_date",
    // amounts
    "amount_untaxed",
    "amount_tax",
    "amount_total",
    "amount_total_cc",
    // terms
    "payment_term_id",
    "fiscal_position_id",
    "incoterm_id",
    "incoterm_location",
    "notes",
    "tax_country_id",
    // logistics (purchase_stock)
    "picking_type_id",
    "dest_address_id",
    "receipt_status",
    "incoming_picking_count",
    "is_shipped",
    "on_time_rate",
    // billing
    "invoice_status",
    "invoice_count",
    "partner_bill_count",
    // the grid
    "order_line",
    // audit
    "create_uid",
    "create_date",
    "write_uid",
    "write_date",
];

export const LINE_FIELDS = [
    "sequence",
    "display_type",
    "product_id",
    "product_template_id",
    "name",
    "date_planned",
    "product_qty",
    "product_uom",
    "product_uom_category_id",
    "product_packaging_id",
    "product_packaging_qty",
    "price_unit",
    "discount",
    "taxes_id",
    "price_subtotal",
    "price_total",
    "price_tax",
    "qty_received",
    "qty_received_manual",
    "qty_received_method",
    "qty_invoiced",
    "qty_to_invoice",
    "state",
    "company_id",
    "currency_id",
    "is_downpayment",
    "product_type",
    // hn_utility
    "packaging_price",
    "markup",
    "margin",
    "on_hand_quantity",
    "is_above_cost",
    // cr_last_purchase_price
    "product_cost",
    "is_override_price",
];

/** Plenty for one order; keeps a runaway line count from stalling the page. */
const LINE_LIMIT = 400;

// ---------------------------------------------------------------------------
// activeField overrides
// ---------------------------------------------------------------------------

/**
 * `order_line` is a one2many and would be excluded from onchange by the rule
 * below, but `amount_untaxed` / `amount_tax` / `amount_total` all depend on it.
 * A real form view gets `on_change="1"` stamped on it by
 * `ir.ui.view._postprocess_on_change` for exactly that reason, which is what
 * makes the totals footer move while you type. Restate it here or the KPI strip
 * freezes until the next save.
 */
export const ORDER_OVERRIDES = {
    order_line: { onChange: true },
};

/**
 * `taxes_id` is a many2many, so the same rule would drop it - but
 * `price_subtotal` / `price_total` / `price_tax` depend on it, and the standard
 * list view does fire an onchange when you retag a line.
 *
 * The three `required` expressions mirror the standard list view. Section and
 * note lines (`display_type` set) and down-payment lines legitimately carry no
 * product, unit or date, and the python fields are not flagged required, so
 * without these the page would either block a valid section line or let an
 * incomplete product line through to the SQL constraint.
 */
export const LINE_OVERRIDES = {
    taxes_id: { onChange: true },
    product_id: { required: "not display_type and not is_downpayment" },
    product_uom: { required: "not display_type and not is_downpayment" },
    date_planned: { required: "not display_type and not is_downpayment" },
};

// ---------------------------------------------------------------------------
// Readonly rules
// ---------------------------------------------------------------------------

/** States in which the vendor block and the order dates are frozen. */
const LOCKED_HEADER_STATES = ["cancel", "done", "purchase"];

/** States in which the whole line grid is frozen. */
export const LOCKED_LINE_STATES = ["done", "cancel"];

/**
 * Per-field readonly predicates, transcribed from `purchase.purchase_order_form`.
 *
 * The page builds its activeFields by hand, so there is no arch for Odoo to
 * evaluate modifiers against - these are the same rules, applied in JS when the
 * cell is rendered.
 */
export const ORDER_READONLY = {
    partner_id: (order) => LOCKED_HEADER_STATES.includes(order.data.state),
    currency_id: (order) => LOCKED_HEADER_STATES.includes(order.data.state),
    company_id: (order) => LOCKED_HEADER_STATES.includes(order.data.state),
    date_order: (order) => LOCKED_HEADER_STATES.includes(order.data.state),
    date_planned: (order) =>
        !["draft", "sent", "to approve", "purchase"].includes(order.data.state),
    payment_term_id: (order) =>
        order.data.invoice_status === "invoiced" || order.data.state === "done",
    fiscal_position_id: (order) =>
        order.data.invoice_status === "invoiced" || order.data.state === "done",
};

export const LINE_READONLY = {
    product_id: (line, order) =>
        ["purchase", "to approve", "done", "cancel"].includes(order.data.state) ||
        line.data.is_downpayment,
    product_uom: (line, order) =>
        ["purchase", "done", "cancel"].includes(order.data.state) || line.data.is_downpayment,
    product_qty: (line) => Boolean(line.data.is_downpayment),
    price_unit: (line) => line.data.qty_invoiced !== 0,
    discount: (line) => line.data.qty_invoiced !== 0,
    taxes_id: (line) => Boolean(line.data.is_downpayment),
    qty_received: (line) =>
        line.data.qty_received_method !== "manual" || line.data.is_downpayment,
};

// ---------------------------------------------------------------------------
// Display layout
// ---------------------------------------------------------------------------

/**
 * `widget` maps to Odoo's own field registry, so formatting (decimal
 * precision, currency, tags) is whatever the rest of the backend does.
 *
 * Markup % / Margin % are stored as plain floats where 32.1 means 32.1%. They
 * deliberately use the default float widget and a "%" suffix - the `percentage`
 * widget would multiply by 100 and show 3210%.
 */
export const ORDER_CARDS = {
    vendor: [
        { name: "partner_id", label: "Vendor" },
        { name: "partner_ref", label: "Vendor Reference" },
        { name: "payment_term_id", label: "Payment Terms" },
        { name: "fiscal_position_id", label: "Fiscal Position" },
        { name: "incoterm_id", label: "Incoterm" },
        { name: "currency_id", label: "Currency" },
    ],
    logistics: [
        { name: "date_order", label: "Order Deadline" },
        { name: "date_approve", label: "Confirmation Date" },
        { name: "date_planned", label: "Expected Arrival" },
        { name: "effective_date", label: "Arrival" },
        { name: "picking_type_id", label: "Deliver To" },
        { name: "dest_address_id", label: "Dropship Address" },
        { name: "receipt_status", label: "Receipt Status" },
    ],
    billing: [
        { name: "invoice_status", label: "Billing Status" },
        { name: "invoice_count", label: "Bills" },
        { name: "amount_untaxed", label: "Untaxed", widget: "monetary", currencyField: "currency_id" },
        { name: "amount_tax", label: "Taxes", widget: "monetary", currencyField: "currency_id" },
        { name: "amount_total", label: "Total", widget: "monetary", currencyField: "currency_id" },
    ],
    audit: [
        { name: "user_id", label: "Buyer" },
        { name: "origin", label: "Source Document" },
        { name: "company_id", label: "Company" },
        { name: "create_uid", label: "Created by" },
        { name: "create_date", label: "Created on" },
        { name: "write_uid", label: "Updated by" },
        { name: "write_date", label: "Last updated" },
    ],
};

/**
 * Cards switched off on this deployment - one list, nothing else to touch.
 *
 * The order page is deliberately lean: a buyer wants the lines, the money and
 * the receipts, and everything below was reference material they scrolled
 * past. None of it is deleted - `vendor`, `logistics` and `notes` are still
 * editable from the ⋯ menu (see SIMPLE_DRAWERS), and every field remains on
 * the standard form behind "Open full form".
 *
 * Valid keys: receipts, logistics, vendor, billing, history, notes, audit.
 * Delete a key to bring its card back.
 */
export const HIDDEN_CARDS = ["logistics", "vendor", "history", "notes", "audit"];

/**
 * Which card each drawer belongs to.
 *
 * A drawer whose card is hidden loses its "Edit …" button, so the page moves
 * it into the ⋯ overflow menu instead of dropping the editor entirely.
 */
export const DRAWER_CARDS = { vendor: "vendor", logistics: "logistics", notes: "notes" };

/**
 * Columns of the inline-editable line grid, in display order.
 *
 * - `optional: "hide"` starts collapsed behind the column chooser.
 * - `states` limits a column to those order states, like the standard list's
 *   `column_invisible="parent.state not in ('purchase','done')"`.
 * - `config` hides the column unless that flag from `get_purchase_master_config`
 *   is true (group membership or optional module).
 */
export const LINE_COLUMNS = [
    { name: "product_id", label: "Product", grow: true, min: 230 },
    { name: "name", label: "Description", optional: "hide", grow: true, min: 200 },
    {
        name: "product_packaging_id",
        label: "Package",
        optional: "show",
        config: "has_packaging",
        min: 130,
    },
    {
        name: "product_packaging_qty",
        label: "Pkg Qty",
        align: "r",
        optional: "show",
        config: "has_packaging",
        min: 84,
    },
    { name: "packaging_price", label: "Pkg Price", align: "r", optional: "show", min: 92 },
    { name: "product_qty", label: "Qty", align: "r", min: 76 },
    { name: "product_uom", label: "UoM", optional: "show", config: "has_uom", min: 96 },
    { name: "price_unit", label: "Unit Price", align: "r", tone: "cost", min: 96 },
    { name: "product_cost", label: "Current Cost", align: "r", optional: "show", min: 96 },
    { name: "on_hand_quantity", label: "On Hand", align: "r", optional: "show", min: 84 },
    { name: "markup", label: "Markup", align: "r", suffix: "%", optional: "hide", min: 84 },
    { name: "margin", label: "Margin", align: "r", suffix: "%", optional: "hide", min: 84 },
    { name: "is_override_price", label: "Override", align: "c", optional: "hide", min: 80 },
    { name: "discount", label: "Disc.%", align: "r", optional: "hide", min: 76 },
    { name: "taxes_id", label: "Taxes", widget: "many2many_tags", optional: "show", min: 160 },
    { name: "date_planned", label: "Expected", optional: "hide", min: 150 },
    {
        name: "qty_received",
        label: "Received",
        align: "r",
        optional: "show",
        states: ["purchase", "done"],
        min: 88,
    },
    {
        name: "qty_invoiced",
        label: "Billed",
        align: "r",
        optional: "show",
        states: ["purchase", "done"],
        min: 88,
    },
    { name: "price_subtotal", label: "Subtotal", align: "r", readonly: true, min: 96 },
];

/** Simple drawers: title/subtitle + a flat list of editable fields. */
export const SIMPLE_DRAWERS = {
    vendor: {
        title: "Edit vendor & terms",
        subtitle: "Who you are buying from and on what terms",
        saved: "Vendor and terms updated",
        menuLabel: "Edit vendor & terms",
        icon: "truck",
        note:
            "Changing the vendor re-runs Odoo's own onchange: taxes, payment terms and " +
            "the fiscal position follow the partner exactly as they do on the standard form. " +
            "The vendor is frozen once the order is confirmed.",
        fields: [
            { name: "partner_id", label: "Vendor", full: true },
            { name: "partner_ref", label: "Vendor Reference" },
            { name: "user_id", label: "Buyer" },
            { name: "payment_term_id", label: "Payment Terms" },
            { name: "fiscal_position_id", label: "Fiscal Position" },
            { name: "incoterm_id", label: "Incoterm" },
            { name: "incoterm_location", label: "Incoterm Location" },
            { name: "currency_id", label: "Currency" },
            { name: "origin", label: "Source Document" },
        ],
    },
    logistics: {
        title: "Edit scheduling",
        subtitle: "Dates and where the goods land",
        saved: "Scheduling updated",
        menuLabel: "Edit scheduling",
        icon: "calendar",
        fields: [
            { name: "date_order", label: "Order Deadline" },
            { name: "date_planned", label: "Expected Arrival" },
            { name: "picking_type_id", label: "Deliver To" },
            { name: "dest_address_id", label: "Dropship Address" },
            { name: "company_id", label: "Company" },
            { name: "priority", label: "Starred", widget: "priority" },
        ],
    },
    notes: {
        title: "Terms and conditions",
        subtitle: "Printed at the bottom of the purchase order",
        saved: "Terms updated",
        menuLabel: "Edit terms and conditions",
        icon: "note",
        fields: [{ name: "notes", label: "Terms and Conditions", full: true }],
    },
};

// ---------------------------------------------------------------------------
// Spec loading
// ---------------------------------------------------------------------------

/**
 * Build the `{ fields, activeFields }` pair the RelationalModel expects,
 * restricted to the names that actually exist on `resModel`.
 *
 * Three flags a view gets for free have to be set here by hand, because
 * `makeActiveField()` defaults all of them to "False":
 *
 * - **readonly / required.** `Field.parseFieldNode` falls back to the python
 *   flag whenever the arch carries no attribute. Without that fallback nothing
 *   is ever flagged as a missing required value (so `save()` posts an
 *   incomplete record and the server answers with a raw SQL constraint instead
 *   of inline "Invalid fields" feedback), and computed/readonly fields stop
 *   being stripped from the write payload by `Record._getChanges`, so values
 *   the server owns (`price_subtotal`, `qty_invoiced`, `markup`, ...) get
 *   written back over the compute.
 *
 * - **onChange.** `Record._getOnchangeValues` only fires the onchange RPC for
 *   fields whose activeField has `onChange`, and the server is what normally
 *   sets it: `ir.ui.view._postprocess_on_change` stamps `on_change="1"` on
 *   every field that `Model._has_onchange` reports as an onchange trigger.
 *   With it left false the page never sends a single onchange, so every
 *   dependency chain is dead on arrival - picking a product never fills the
 *   price or the description, hn_utility's `packaging_price` never divides down
 *   into `price_unit`, and the line subtotal never moves.
 *
 * `_has_onchange` needs the whole arch to answer exactly ("is a field that
 * depends on me also on screen?"), which the client can't reproduce without a
 * round trip, so this errs the safe way and enables it for every scalar field.
 * The result is identical - a field with no onchange method and no dependents
 * simply returns no values - it just costs one extra RPC on those. x2many and
 * html fields are off by default and switched back on case by case in
 * ORDER_OVERRIDES / LINE_OVERRIDES.
 *
 * @param {Object} allFields result of `fields_get()` for the model
 * @param {string[]} candidates names we would like to use
 * @param {Object} overrides per-field `{required, onChange}` overrides
 */
const NO_ONCHANGE_TYPES = ["one2many", "many2many", "binary", "html", "json"];

const X2M_TYPES = ["one2many", "many2many"];

/**
 * Minimal `related` spec for an x2many rendered as tags.
 *
 * `getFieldsSpec` only asks the server for sub-fields when the activeField
 * carries a `related`, so a bare x2many comes back as ids and every tag renders
 * as an empty chip (line Taxes). A real view never hits this because
 * `Field.parseFieldNode` merges `Many2ManyTagsField.relatedFields`, which asks
 * for display_name; building activeFields by hand skips that step, so ask for
 * it here.
 *
 * The `order_line` one2many has its `related` replaced by
 * `loadPurchaseMasterSpec` right after.
 */
function tagRelatedSpec() {
    return {
        fields: {
            id: { name: "id", type: "integer" },
            display_name: { name: "display_name", type: "char" },
        },
        activeFields: {
            id: makeActiveField({ readonly: true }),
            display_name: makeActiveField(),
        },
    };
}

function buildSpec(allFields, candidates, overrides = {}) {
    const fields = {};
    const activeFields = {};
    for (const name of candidates) {
        const definition = allFields[name];
        if (!definition) {
            continue;
        }
        const extra = overrides[name] || {};
        fields[name] = definition;
        activeFields[name] = makeActiveField({
            readonly: definition.readonly,
            required: "required" in extra ? extra.required : definition.required,
            onChange:
                "onChange" in extra ? extra.onChange : !NO_ONCHANGE_TYPES.includes(definition.type),
        });
        if (X2M_TYPES.includes(definition.type)) {
            activeFields[name].related = tagRelatedSpec();
        }
    }
    return { fields, activeFields };
}

/**
 * Load every `fields_get()` the page needs and assemble the model config.
 *
 * @param {Object} orm the orm service
 * @returns {Promise<Object>} spec with `fields`, `activeFields`, `has`, `hasLine`
 */
export async function loadPurchaseMasterSpec(orm) {
    const [orderFields, lineFields] = await Promise.all(
        ["purchase.order", "purchase.order.line"].map((model) =>
            // A model whose module is not installed must not take the page down
            // with it - treat it as "no fields" and let the intersection drop
            // whatever depends on it.
            orm.call(model, "fields_get", []).catch(() => ({}))
        )
    );

    const spec = buildSpec(orderFields, ORDER_FIELDS, ORDER_OVERRIDES);

    if (spec.fields.order_line) {
        if (Object.keys(lineFields).length) {
            spec.activeFields.order_line.related = buildSpec(
                lineFields,
                LINE_FIELDS,
                LINE_OVERRIDES
            );
            spec.activeFields.order_line.limit = LINE_LIMIT;
        } else {
            delete spec.fields.order_line;
            delete spec.activeFields.order_line;
        }
    }

    const stateField = spec.fields.state;
    return {
        ...spec,
        has: (name) => name in spec.fields,
        hasLine: (name) => Boolean(spec.activeFields.order_line?.related?.fields?.[name]),
        // Read the state labels off the field itself so purchase_no_rfq's
        // "Draft" / "Sent" renames show up here too.
        stateLabels: Object.fromEntries((stateField && stateField.selection) || []),
    };
}

/**
 * Drop the entries of a layout list whose field is missing.
 *
 * @param {Object[]} entries layout descriptors carrying a `name`
 * @param {function(string): boolean} has membership test
 */
export function visible(entries, has) {
    return entries.filter((entry) => has(entry.name));
}
