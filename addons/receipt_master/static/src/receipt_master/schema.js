/** @odoo-module **/

import { makeActiveField } from "@web/model/relational_model/utils";

/**
 * Declarative description of the Receipt Master page.
 *
 * Every name below must already exist on this database - this module adds no
 * fields. Names are intersected with `fields_get()` at load time, so a card or
 * a grid column simply drops the rows whose module is not installed instead of
 * blowing up. That is why optional, module-provided fields (product_cost,
 * updated_price, purchase_id, location_final_id, ...) can sit in the same list
 * as core ones.
 */

// ---------------------------------------------------------------------------
// Field candidates, per model
// ---------------------------------------------------------------------------

export const PICKING_FIELDS = [
    // identity
    "name",
    "priority",
    "state",
    "picking_type_id",
    "picking_type_code",
    "partner_id",
    "origin",
    "user_id",
    "company_id",
    "group_id",
    "owner_id",
    // dates
    "scheduled_date",
    "date_deadline",
    "date_done",
    "date",
    "has_deadline_issue",
    // locations & policy
    "location_id",
    "location_dest_id",
    "move_type",
    // flags the workflow bar and the grid read
    "is_locked",
    "show_check_availability",
    "show_allocation",
    "show_next_pickings",
    "has_packages",
    "has_scrap_move",
    "has_tracking",
    "picking_type_entire_packs",
    "use_create_lots",
    "use_existing_lots",
    "printed",
    "products_availability",
    "products_availability_state",
    // related documents.
    // `purchase_id` and `sale_id` are deliberately absent: nothing on the page
    // renders them (the source order comes from `get_receipt_master_stats`),
    // and `sale_id` is a *writable* stored related to `group_id.sale_id`, so
    // simply carrying it would put `sale_id: false` in the create payload and,
    // on any future edit, write back through to the sales order link.
    "backorder_id",
    "return_count",
    // the grid
    "move_ids_without_package",
    // note
    "note",
    // audit
    "create_uid",
    "create_date",
    "write_uid",
    "write_date",
];

export const MOVE_FIELDS = [
    "sequence",
    "product_id",
    // `name` is required on stock.move and is filled by the product onchange.
    // The standard list carries it as a column_invisible field for exactly the
    // same reason; drop it and every new line fails its NOT NULL constraint.
    "name",
    "description_picking",
    "product_uom_qty",
    "quantity",
    "product_uom",
    "product_uom_category_id",
    "product_packaging_id",
    "picked",
    "lot_ids",
    "has_tracking",
    "is_storable",
    "date",
    "date_deadline",
    "location_id",
    "location_dest_id",
    "location_final_id",
    "state",
    "company_id",
    "picking_id",
    "picking_type_id",
    "picking_code",
    "partner_id",
    "scrapped",
    "additional",
    "move_lines_count",
    "is_locked",
    "is_quantity_done_editable",
    "is_initial_demand_editable",
    "show_details_visible",
    "show_lots_text",
    "show_lots_m2o",
    "display_import_lot",
    "product_qty",
    // purchase_stock
    "purchase_line_id",
    // cr_last_purchase_price / stock_last_purchase_price
    "product_cost",
    "updated_price",
];

/** Plenty for one receipt; keeps a runaway line count from stalling the page. */
const MOVE_LIMIT = 400;

// ---------------------------------------------------------------------------
// activeField overrides
// ---------------------------------------------------------------------------

/**
 * `move_ids_without_package` is a one2many and would be excluded from onchange
 * by the rule below, but the picking's own state, availability and locked flags
 * are derived from its moves. A real form view gets `on_change="1"` stamped on
 * it by `ir.ui.view._postprocess_on_change` for that reason. Restate it here or
 * the header badges freeze until the next save.
 */
export const PICKING_OVERRIDES = {
    move_ids_without_package: { onChange: true },
};

/**
 * `lot_ids` is a many2many, so the same rule would drop it - but it carries an
 * inverse (`_set_lot_ids`) that rebuilds the move lines, and the standard list
 * does fire an onchange when you retag a move.
 *
 * `product_qty` is the one field on this page that *must* be forced readonly by
 * hand. It is computed-with-inverse, so `fields_get` reports it writable and
 * `Record._getChanges` happily puts it in the create payload - and its inverse
 * is `_set_product_qty`, which does nothing but `raise UserError("... a
 * programming error setting the `product_qty` field instead of the
 * `product_uom_qty`.")`. Every save of a new line died on it. The standard list
 * stamps `readonly="1"` on the same field for exactly this reason; there is no
 * arch here to carry that attribute, so it is stated here instead.
 */
export const MOVE_OVERRIDES = {
    lot_ids: { onChange: true },
    product_qty: { readonly: true },
};

// ---------------------------------------------------------------------------
// Readonly rules
// ---------------------------------------------------------------------------

/** States in which the whole operations grid is frozen. */
export const LOCKED_MOVE_STATES = ["cancel"];

/**
 * Per-field readonly predicates, transcribed from `stock.view_picking_form`.
 *
 * The page builds its activeFields by hand, so there is no arch for Odoo to
 * evaluate modifiers against - these are the same rules, applied in JS when the
 * cell is rendered.
 */
export const PICKING_READONLY = {
    partner_id: (picking) => ["cancel", "done"].includes(picking.data.state),
    picking_type_id: (picking) => ["done", "cancel"].includes(picking.data.state),
    location_id: (picking) => picking.data.state === "done",
    location_dest_id: (picking) => picking.data.state === "done",
    scheduled_date: (picking) => ["cancel", "done"].includes(picking.data.state),
    origin: (picking) => ["cancel", "done"].includes(picking.data.state),
    owner_id: (picking) => ["cancel", "done"].includes(picking.data.state),
    move_type: (picking) => ["cancel", "done"].includes(picking.data.state),
    user_id: (picking) => ["cancel", "done"].includes(picking.data.state),
};

export const MOVE_READONLY = {
    product_id: (move) =>
        (move.data.state !== "draft" && !move.data.additional) || move.data.move_lines_count > 0,
    product_uom: (move) => move.data.state !== "draft" && !move.data.additional,
    product_uom_qty: (move) => !move.data.is_initial_demand_editable,
    quantity: (move) => !move.data.is_quantity_done_editable,
    product_packaging_id: (move) => !move.data.product_id,
    picked: (move, picking) => picking.data.state === "draft",
};

// ---------------------------------------------------------------------------
// Display layout
// ---------------------------------------------------------------------------

/**
 * Cards of the "Receipt management" section the store does not use, so the
 * screen stays down to what is actually filled in. Nothing is deleted: take a
 * name out of this set and the card - and the edit drawer behind it - is back.
 *
 * Names match the keys of `PICKING_CARDS` plus `related` (related transfers),
 * `vendor` (vendor history) and `note` (internal note), which are drawn from
 * `get_receipt_master_stats` rather than from a field list.
 */
export const HIDDEN_CARDS = new Set(["scheduling", "related", "vendor", "note", "audit"]);

/**
 * `config` gates an entry on a flag from `get_receipt_master_config` - the
 * group memberships the standard form spells `groups="…"`. Without it a user
 * with neither consignment nor multi-location enabled would be shown three
 * fields the standard form hides from them.
 */
export const PICKING_CARDS = {
    source: [
        { name: "partner_id", label: "Receive From" },
        { name: "origin", label: "Source Document" },
        { name: "owner_id", label: "Assign Owner", config: "has_owner" },
        { name: "user_id", label: "Responsible" },
        { name: "group_id", label: "Procurement Group" },
    ],
    scheduling: [
        { name: "scheduled_date", label: "Scheduled Date" },
        { name: "date_deadline", label: "Deadline" },
        { name: "date_done", label: "Effective Date" },
        { name: "date", label: "Created On" },
    ],
    operation: [
        { name: "picking_type_id", label: "Operation Type" },
        { name: "location_id", label: "Source Location", config: "has_multi_locations" },
        { name: "location_dest_id", label: "Destination Location", config: "has_multi_locations" },
        { name: "move_type", label: "Shipping Policy" },
        { name: "company_id", label: "Company" },
    ],
    audit: [
        { name: "backorder_id", label: "Back Order of" },
        { name: "printed", label: "Printed" },
        { name: "create_uid", label: "Created by" },
        { name: "create_date", label: "Created on" },
        { name: "write_uid", label: "Updated by" },
        { name: "write_date", label: "Last updated" },
    ],
};

/**
 * Columns of the inline-editable operations grid, in display order.
 *
 * - `optional: "hide"` starts collapsed behind the column chooser.
 * - `notStates` hides the column in those picking states, like the standard
 *   list's `column_invisible="parent.state == 'draft'"`.
 * - `config` hides the column unless that flag from `get_receipt_master_config`
 *   is true (group membership or optional module).
 */
export const MOVE_COLUMNS = [
    { name: "product_id", label: "Product", grow: true, min: 240 },
    { name: "description_picking", label: "Description", optional: "hide", grow: true, min: 200 },
    {
        name: "product_packaging_id",
        label: "Packaging",
        optional: "show",
        config: "has_packaging",
        min: 130,
    },
    { name: "product_uom_qty", label: "Demand", align: "r", min: 84 },
    {
        name: "quantity",
        label: "Received",
        align: "r",
        tone: "qty",
        notStates: ["draft"],
        min: 88,
    },
    // Not a field: received minus demand, worked out on the datapoints and
    // drawn by the page itself. `virtual` is what keeps it past the
    // `fields_get()` intersection every other column has to survive, and what
    // tells the grid to render a pill instead of a `Field`.
    {
        name: "variance",
        label: "Variance",
        align: "c",
        virtual: true,
        notStates: ["draft"],
        min: 104,
    },
    { name: "product_uom", label: "Unit", optional: "show", config: "has_uom", min: 96 },
    {
        name: "product_cost",
        label: "Cost Price",
        align: "r",
        optional: "show",
        config: "has_product_cost",
        min: 96,
    },
    {
        name: "updated_price",
        label: "Updated Price",
        align: "r",
        optional: "show",
        config: "has_updated_price",
        min: 108,
    },
    {
        name: "picked",
        label: "Picked",
        align: "c",
        optional: "hide",
        notStates: ["draft"],
        min: 74,
    },
    {
        name: "lot_ids",
        label: "Lot / Serial",
        widget: "many2many_tags",
        optional: "hide",
        config: "has_lots",
        notStates: ["draft"],
        min: 160,
    },
    {
        name: "location_final_id",
        label: "Final Location",
        optional: "hide",
        config: "has_multi_locations",
        min: 150,
    },
    { name: "date", label: "Date", optional: "hide", min: 150 },
    { name: "date_deadline", label: "Deadline", optional: "hide", min: 150 },
];

/** Simple drawers: title/subtitle + a flat list of editable fields. */
export const SIMPLE_DRAWERS = {
    source: {
        title: "Edit source & contact",
        subtitle: "Who the goods come from and what raised this receipt",
        saved: "Source and contact updated",
        note:
            "Changing the contact re-runs Odoo's own onchange exactly as it does on the " +
            "standard form. The contact and the source document are frozen once the " +
            "receipt is validated or cancelled.",
        fields: [
            { name: "partner_id", label: "Receive From", full: true },
            { name: "origin", label: "Source Document" },
            { name: "user_id", label: "Responsible" },
            { name: "owner_id", label: "Assign Owner", config: "has_owner" },
            // `group_id` is readonly on the model, so it stays on the card as
            // reference and out of the editor, where it would be a dead input.
        ],
    },
    scheduling: {
        title: "Edit scheduling",
        subtitle: "When the goods are expected",
        saved: "Scheduling updated",
        note:
            "The scheduled date is what the Late chip and the late counter on the board " +
            "are measured against.",
        fields: [
            { name: "scheduled_date", label: "Scheduled Date" },
            { name: "date_deadline", label: "Deadline" },
            { name: "priority", label: "Starred", widget: "priority" },
        ],
    },
    operation: {
        title: "Edit operation & locations",
        subtitle: "Which operation type handles it and where the goods land",
        saved: "Operation updated",
        fields: [
            { name: "picking_type_id", label: "Operation Type", full: true },
            { name: "location_id", label: "Source Location", config: "has_multi_locations" },
            {
                name: "location_dest_id",
                label: "Destination Location",
                config: "has_multi_locations",
            },
            { name: "move_type", label: "Shipping Policy" },
            { name: "company_id", label: "Company" },
        ],
    },
    note: {
        title: "Internal note",
        subtitle: "Printed on the picking operations sheet",
        saved: "Note updated",
        fields: [{ name: "note", label: "Note", full: true }],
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
 *   the server owns (`state`, `product_qty`, `move_lines_count`, ...) get
 *   written back over the compute.
 *
 * - **onChange.** `Record._getOnchangeValues` only fires the onchange RPC for
 *   fields whose activeField has `onChange`, and the server is what normally
 *   sets it: `ir.ui.view._postprocess_on_change` stamps `on_change="1"` on
 *   every field that `Model._has_onchange` reports as an onchange trigger.
 *   With it left false the page never sends a single onchange, so every
 *   dependency chain is dead on arrival - picking a product never fills the
 *   move description, the unit of measure or the source location, and changing
 *   the operation type never moves the destination location.
 *
 * `_has_onchange` needs the whole arch to answer exactly ("is a field that
 * depends on me also on screen?"), which the client can't reproduce without a
 * round trip, so this errs the safe way and enables it for every scalar field.
 * The result is identical - a field with no onchange method and no dependents
 * simply returns no values - it just costs one extra RPC on those. x2many and
 * html fields are off by default and switched back on case by case in
 * PICKING_OVERRIDES / MOVE_OVERRIDES.
 *
 * @param {Object} allFields result of `fields_get()` for the model
 * @param {string[]} candidates names we would like to use
 * @param {Object} overrides per-field `{required, onChange}` overrides
 */
const NO_ONCHANGE_TYPES = ["one2many", "many2many", "binary", "html", "json", "properties"];

const X2M_TYPES = ["one2many", "many2many"];

/**
 * Minimal `related` spec for an x2many rendered as tags.
 *
 * `getFieldsSpec` only asks the server for sub-fields when the activeField
 * carries a `related`, so a bare x2many comes back as ids and every tag renders
 * as an empty chip (the Lot / Serial column). A real view never hits this
 * because `Field.parseFieldNode` merges `Many2ManyTagsField.relatedFields`,
 * which asks for display_name; building activeFields by hand skips that step,
 * so ask for it here.
 *
 * The `move_ids_without_package` one2many has its `related` replaced by
 * `loadReceiptMasterSpec` right after.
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
            readonly: "readonly" in extra ? extra.readonly : definition.readonly,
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
 * @returns {Promise<Object>} spec with `fields`, `activeFields`, `has`, `hasMove`
 */
export async function loadReceiptMasterSpec(orm) {
    const [pickingFields, moveFields] = await Promise.all(
        ["stock.picking", "stock.move"].map((model) =>
            // A model whose module is not installed must not take the page down
            // with it - treat it as "no fields" and let the intersection drop
            // whatever depends on it.
            orm.call(model, "fields_get", []).catch(() => ({}))
        )
    );

    const spec = buildSpec(pickingFields, PICKING_FIELDS, PICKING_OVERRIDES);

    if (spec.fields.move_ids_without_package) {
        if (Object.keys(moveFields).length) {
            spec.activeFields.move_ids_without_package.related = buildSpec(
                moveFields,
                MOVE_FIELDS,
                MOVE_OVERRIDES
            );
            spec.activeFields.move_ids_without_package.limit = MOVE_LIMIT;
        } else {
            delete spec.fields.move_ids_without_package;
            delete spec.activeFields.move_ids_without_package;
        }
    }

    const stateField = spec.fields.state;
    return {
        ...spec,
        has: (name) => name in spec.fields,
        hasMove: (name) =>
            Boolean(spec.activeFields.move_ids_without_package?.related?.fields?.[name]),
        stateLabels: Object.fromEntries((stateField && stateField.selection) || []),
    };
}

/**
 * Drop the entries of a layout list whose field is missing, or whose `config`
 * flag is off (a group the user is not in, an optional module that is absent).
 *
 * An unknown flag is treated as *on*: a config call that failed must degrade
 * into showing everything, not into an empty page.
 *
 * @param {Object[]} entries layout descriptors carrying a `name`
 * @param {function(string): boolean} has membership test
 * @param {Object} config result of `get_receipt_master_config`
 */
export function visible(entries, has, config = {}) {
    return entries.filter(
        (entry) => has(entry.name) && (!entry.config || config[entry.config] !== false)
    );
}
