/** @odoo-module **/

import { makeActiveField } from "@web/model/relational_model/utils";

/**
 * Declarative description of the Product Master page.
 *
 * Every name below must already exist on this database - this module adds no
 * fields. Names are intersected with `fields_get()` at load time, so a card
 * simply drops the rows whose module is not installed instead of blowing up.
 * That is why optional, module-provided fields (cost_markup_percentage,
 * cr_is_case, product_barcode, ...) can sit in the same list as core ones.
 */

// ---------------------------------------------------------------------------
// Field candidates, per model
// ---------------------------------------------------------------------------

export const TEMPLATE_FIELDS = [
    // identity
    "name",
    "default_code",
    "barcode",
    "categ_id",
    "active",
    "type",
    "is_storable",
    "uom_id",
    "uom_po_id",
    "product_variant_count",
    "product_variant_id",
    // image_1920 backs the uploader in the General drawer; the header thumbnail
    // is served from /web/image instead, so no other image field is loaded.
    "image_1920",
    "company_id",
    "currency_id",
    "cost_currency_id",
    // pricing  (hn_utility owns the compute/inverse chain on these)
    "list_price",
    "standard_price",
    "cost_markup_percentage",
    "sale_markup_percentage",
    "is_manual_price",
    "taxes_id",
    "supplier_taxes_id",
    // availability
    "sale_ok",
    "purchase_ok",
    "available_in_pos",
    "pos_categ_ids",
    "is_ebt",
    // stock. NB: `free_qty` is deliberately absent - it exists on
    // product.product only, never on product.template.
    "qty_available",
    "virtual_available",
    "incoming_qty",
    "outgoing_qty",
    "reserved_qty",
    // liquor / POS specifics that already exist on this database
    "case_size",
    "card_price",
    "desc_limit",
    // relations rendered as their own cards
    "packaging_ids",
    "product_barcode",
    "multi_barcode_for_product",
    "company_barcode_id",
];

export const PACKAGING_FIELDS = [
    "name",
    "package_type_id",
    "qty",
    "product_uom_id",
    "barcode",
    "sequence",
    "company_id",
    "product_id",
    // cr_pos_product_package / hn_utility
    "cr_show_in_pos",
    "cr_is_case",
    "cost",
    "cost_markup_percentage",
    "sale_markup_percentage",
    "list_price",
    // purchase / sale
    "purchase",
    "sales",
];

export const BARCODE_FIELDS = [
    "barcode",
    "packaging_id",
    "model_ids",
    "company_id",
    "product_id",
    "product_tmpl_id",
    "multi_barcode_for_product",
];

/** x2many field -> candidate sub-fields. */
export const RELATED_FIELDS = {
    packaging_ids: PACKAGING_FIELDS,
    product_barcode: BARCODE_FIELDS,
};

/** x2many field -> model, needed to fetch its own `fields_get()`. */
export const RELATED_MODELS = {
    packaging_ids: "product.packaging",
    product_barcode: "product.barcode",
};

/** Plenty for a product; keeps a runaway line count from stalling the page. */
const X2M_LIMIT = 200;

// ---------------------------------------------------------------------------
// Display layout
// ---------------------------------------------------------------------------

/**
 * `widget` maps to Odoo's own field registry, so formatting (decimal
 * precision, currency, tags) is whatever the rest of the backend does.
 *
 * Markup % / Margin % are stored as plain floats where 32.1 means 32.1%. They
 * deliberately use the `float` widget and a "%" suffix - the `percentage`
 * widget would multiply by 100 and show 3210%.
 */

export const CARD_FIELDS = {
    general: [
        { name: "default_code", label: "Internal Reference" },
        { name: "barcode", label: "Barcode" },
        { name: "categ_id", label: "Category" },
        { name: "pos_categ_ids", label: "POS Category", widget: "many2many_tags" },
        { name: "type", label: "Product Type" },
        { name: "uom_id", label: "Unit of Measure" },
        { name: "uom_po_id", label: "Purchase UoM" },
        { name: "case_size", label: "Case Size" },
    ],
    pricing: [
        { name: "standard_price", label: "Cost", widget: "monetary", currencyField: "cost_currency_id" },
        { name: "cost_markup_percentage", label: "Markup %", suffix: "%" },
        { name: "sale_markup_percentage", label: "Margin %", suffix: "%", tone: "pos" },
        { name: "list_price", label: "Sale Price", widget: "monetary", currencyField: "currency_id" },
        { name: "card_price", label: "Card Price", widget: "monetary", currencyField: "currency_id" },
        { name: "taxes_id", label: "Customer Taxes", widget: "many2many_tags" },
        { name: "desc_limit", label: "Discount Limit", suffix: "%" },
    ],
    inventory: [
        { name: "qty_available", label: "On Hand" },
        { name: "virtual_available", label: "Forecasted", tone: "pos" },
        { name: "reserved_qty", label: "Reserved" },
        { name: "incoming_qty", label: "Incoming" },
        { name: "outgoing_qty", label: "Outgoing" },
    ],
    availability: [
        { name: "sale_ok", label: "Can be Sold", widget: "boolean" },
        { name: "purchase_ok", label: "Can be Purchased", widget: "boolean" },
        { name: "available_in_pos", label: "Available in POS", widget: "boolean" },
        { name: "is_storable", label: "Track Inventory", widget: "boolean" },
        { name: "is_ebt", label: "EBT Eligible", widget: "boolean" },
        { name: "active", label: "Active", widget: "boolean" },
    ],
};

/** Columns of the wide Packaging table, in mockup order. */
export const PACKAGING_COLUMNS = [
    { name: "name", label: "Packaging", grow: true },
    { name: "package_type_id", label: "Package type" },
    { name: "qty", label: "Units per pack", align: "r" },
    { name: "cr_show_in_pos", label: "Show in POS", align: "c", widget: "boolean" },
    { name: "cr_is_case", label: "Is case", align: "c", widget: "boolean" },
    { name: "cost", label: "Cost", align: "r" },
    { name: "cost_markup_percentage", label: "Markup %", align: "r", suffix: "%" },
    { name: "sale_markup_percentage", label: "Margin %", align: "r", suffix: "%", tone: "pos" },
    { name: "list_price", label: "Sale price", align: "r" },
    { name: "product_uom_id", label: "Unit" },
    { name: "purchase", label: "Purchase", align: "c", widget: "boolean" },
    { name: "sales", label: "Sales", align: "c", widget: "boolean" },
];

/**
 * Pack sizes offered as one-tap chips in the Packaging drawer.
 *
 * Taken from what this database actually holds: 6 (76 lines), 12 (51), 24 (37),
 * 18, 15, 4, 2. Five chips cover all but a handful; the rest is typed.
 */
export const QUICK_PACK_SIZES = [2, 4, 6, 12, 24];

/**
 * Editable rows inside the Packaging drawer.
 *
 * `qty` leads: it is the one number that decides what the pack costs and sells
 * for, and the one that was being left at 1 while the name and the package type
 * both read "6". Package type follows it - in this database every real line has
 * name = package type = qty - and Quick add fills all three at once.
 *
 * `cost` is typeable here: `hn_utility` gives product.packaging `cost` an
 * inverse, so a figure that differs from product cost x contained qty sticks on
 * the line instead of being recomputed away. Company, packaging barcode and
 * sequence are deliberately absent - the company follows the product, barcodes
 * are edited in the Barcodes card and the line order is the create order.
 */
export const PACKAGING_EDITOR = {
    full: [{ name: "name", label: "Pack name" }],
    pairs: [
        [
            { name: "qty", label: "Units per pack" },
            { name: "package_type_id", label: "Package type" },
        ],
        [
            { name: "cost", label: "Cost" },
            { name: "cost_markup_percentage", label: "Markup %" },
        ],
        [
            { name: "list_price", label: "Sale price" },
            { name: "sale_markup_percentage", label: "Margin %", readonly: true },
        ],
        [{ name: "product_uom_id", label: "Unit of measure" }],
    ],
    flags: [
        { name: "cr_show_in_pos", label: "Show in POS" },
        { name: "cr_is_case", label: "Is case" },
        { name: "purchase", label: "Purchase" },
        { name: "sales", label: "Sales" },
    ],
};

export const BARCODE_COLUMNS = [
    { name: "barcode", label: "Barcode", grow: true },
    { name: "packaging_id", label: "Applies to" },
    { name: "model_ids", label: "Used for" },
];

/**
 * Editable cells inside the Barcodes drawer - deliberately shorter than the
 * card table above: `packaging_id` / `model_ids` stay read-only there.
 */
export const BARCODE_EDITOR = [{ name: "barcode", label: "Barcode", grow: true }];

/** Simple drawers: title/subtitle + a flat list of editable fields. */
export const SIMPLE_DRAWERS = {
    general: {
        title: "Edit general information",
        subtitle: "Product identity and attributes",
        saved: "General information updated",
        fields: [
            { name: "name", label: "Product name", full: true },
            // Barcodes are edited in the Barcodes card, case size on the
            // product form - both stay out of this drawer on purpose.
            { name: "image_1920", label: "Product image", widget: "image", full: true, width: 132, height: 132 },
            { name: "default_code", label: "Internal Reference" },
            { name: "categ_id", label: "Category" },
            { name: "pos_categ_ids", label: "POS Category", widget: "many2many_tags" },
            { name: "type", label: "Product Type" },
            { name: "uom_id", label: "Unit of Measure" },
            { name: "uom_po_id", label: "Purchase UoM" },
        ],
    },
    pricing: {
        title: "Update pricing",
        subtitle: "Single-unit price · pack prices live in Packaging",
        saved: "Pricing updated",
        note:
            "Cost, Markup % and Sale Price recompute each other exactly as they do on the " +
            "standard product form. Editing Sale Price marks the price as manual; editing " +
            "Markup % hands control back to the computed price.",
        fields: [
            { name: "standard_price", label: "Cost", widget: "monetary", currencyField: "cost_currency_id" },
            { name: "cost_markup_percentage", label: "Markup %" },
            { name: "list_price", label: "Sale Price", widget: "monetary", currencyField: "currency_id" },
            { name: "sale_markup_percentage", label: "Margin %", readonly: true },
            { name: "is_manual_price", label: "Manual Sale Price", widget: "boolean" },
            { name: "taxes_id", label: "Customer Taxes", widget: "many2many_tags", full: true },
            { name: "supplier_taxes_id", label: "Vendor Taxes", widget: "many2many_tags", full: true },
        ],
    },
    availability: {
        title: "Edit availability",
        subtitle: "Where this product can be sold",
        saved: "Availability updated",
        fields: [
            { name: "sale_ok", label: "Can be Sold", widget: "boolean" },
            { name: "purchase_ok", label: "Can be Purchased", widget: "boolean" },
            { name: "available_in_pos", label: "Available in POS", widget: "boolean" },
            { name: "is_storable", label: "Track Inventory", widget: "boolean" },
            { name: "is_ebt", label: "EBT Eligible", widget: "boolean" },
            { name: "active", label: "Active", widget: "boolean" },
        ],
    },
};

/**
 * The "New product" page.
 *
 * Same full-page shell as the record page - topbar, header, cards - so "New
 * product" lands on the Product Master form rather than on a side drawer. Each
 * section below is one card; `wide` makes it span the grid.
 *
 * Creating from here creates a ``product.template``, which is the only correct
 * entry point: ``product.template.create()`` runs ``_create_variant_ids()`` and
 * then copies the fields listed by ``_get_related_fields_variant_template()``
 * (``barcode``, ``default_code``, ``standard_price``, ``volume``, ``weight``,
 * ``packaging_ids``, ``product_properties``) onto the variant it just made, so
 * the ``product.product`` half of the pair comes out complete without this page
 * touching it. Creating a ``product.product`` directly would need a template
 * anyway, and would skip that copy.
 *
 * Only these fields are loaded into the create model, and deliberately so: a
 * new record ships *every* non-readonly field it holds in the create payload
 * (``Record._getChanges`` runs over the onchange defaults), so the page's full
 * field list would post relations and stock figures the server owns. The
 * x2many cards - packaging and barcodes - are left out for the same
 * reason plus one of their own: ``packaging_ids`` only works once the template
 * has exactly one variant, which is not true until the create returns. They are
 * filled in on the product page the create lands on.
 */
export const CREATE_PAGE = {
    title: "New product",
    subtitle: "Creates the product and its variant",
    saved: "Product created",
    note:
        "Saving creates the product template and its variant together, and the barcode " +
        "typed here is copied onto the variant and registered as its first scannable " +
        "barcode. Packaging and extra barcodes are added on the product page " +
        "this opens next.",
    sections: [
        {
            key: "identity",
            title: "Identity",
            subtitle: "Product identity & attributes",
            icon: "box",
            wide: true,
            fields: [
                { name: "name", label: "Product name", full: true },
                { name: "default_code", label: "Internal Reference" },
                { name: "barcode", label: "Barcode" },
                { name: "categ_id", label: "Category" },
                { name: "pos_categ_ids", label: "POS Category", widget: "many2many_tags" },
                { name: "type", label: "Product Type" },
                { name: "is_storable", label: "Track Inventory", widget: "boolean" },
                { name: "uom_id", label: "Unit of Measure" },
                { name: "uom_po_id", label: "Purchase UoM" },
                { name: "case_size", label: "Case Size" },
                // Last: the uploader is far taller than an input, so anywhere
                // else in the grid it leaves a dead row beside it.
                {
                    name: "image_1920",
                    label: "Product image",
                    widget: "image",
                    width: 132,
                    height: 132,
                },
            ],
        },
        {
            key: "pricing",
            title: "Pricing",
            subtitle: "Cost, markup & sale price",
            icon: "dollar",
            fields: [
                {
                    name: "standard_price",
                    label: "Cost",
                    widget: "monetary",
                    currencyField: "cost_currency_id",
                },
                { name: "cost_markup_percentage", label: "Markup %" },
                {
                    name: "list_price",
                    label: "Sale Price",
                    widget: "monetary",
                    currencyField: "currency_id",
                },
                { name: "is_manual_price", label: "Manual Sale Price", widget: "boolean" },
                { name: "taxes_id", label: "Customer Taxes", widget: "many2many_tags", full: true },
                {
                    name: "supplier_taxes_id",
                    label: "Vendor Taxes",
                    widget: "many2many_tags",
                    full: true,
                },
                { name: "desc_limit", label: "Discount Limit (%)" },
            ],
        },
        {
            key: "availability",
            title: "Availability",
            subtitle: "Where this product can be sold",
            icon: "shield",
            fields: [
                { name: "sale_ok", label: "Can be Sold", widget: "boolean" },
                { name: "purchase_ok", label: "Can be Purchased", widget: "boolean" },
                { name: "available_in_pos", label: "Available in POS", widget: "boolean" },
                { name: "is_ebt", label: "EBT Eligible", widget: "boolean" },
            ],
        },
    ],
};

/**
 * Fields the create model loads: everything the page shows, plus the two
 * currency fields the monetary widgets read. Both are computes without an
 * inverse, so they are readonly and never reach the create payload.
 */
export const CREATE_FIELDS = [
    "currency_id",
    "cost_currency_id",
    ...CREATE_PAGE.sections.flatMap((section) => section.fields.map((entry) => entry.name)),
];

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
 *   incomplete record and the server answers with a raw ValidationError
 *   instead of inline "Invalid fields" feedback), and computed/related
 *   readonly fields stop being stripped from the write payload by
 *   `Record._getChanges`, so values the server owns (product.packaging `cost`
 *   / `sale_markup_percentage`, ...) get written back over the compute.
 *
 * - **onChange.** `Record._getOnchangeValues` only fires the onchange RPC for
 *   fields whose activeField has `onChange`, and the server is what normally
 *   sets it: `ir.ui.view._postprocess_on_change` stamps `on_change="1"` on
 *   every field that `Model._has_onchange` reports as an onchange trigger.
 *   With it left false the page never sends a single onchange, so every
 *   dependency chain is dead on arrival - product.packaging Markup % never
 *   recomputes the Sale price, Contained qty never recomputes the Cost, and
 *   hn_utility's Cost -> Sale price chain on the template never runs.
 *
 * `_has_onchange` needs the whole arch to answer exactly ("is a field that
 * depends on me also on screen?"), which the client can't reproduce without a
 * round trip, so this errs the safe way and enables it for every scalar field.
 * The result is identical - a field with no onchange method and no dependents
 * simply returns no values - it just costs one extra RPC on those. x2many
 * fields are left off on purpose: they would fire a second, redundant onchange
 * on the *parent* for every keystroke inside a line, and nothing on
 * product.template depends on packaging_ids / product_barcode.
 * Binary is left off so an image upload isn't echoed back to the server.
 *
 * @param {Object} allFields result of `fields_get()` for `resModel`
 * @param {string[]} candidates names we would like to use
 */
const NO_ONCHANGE_TYPES = ["one2many", "many2many", "binary"];

const X2M_TYPES = ["one2many", "many2many"];

/**
 * Minimal `related` spec for an x2many rendered as tags.
 *
 * `getFieldsSpec` only asks the server for sub-fields when the activeField
 * carries a `related`, so a bare x2many comes back as ids and every tag
 * renders as an empty chip (POS Category, Customer Taxes, Vendor Taxes). A
 * real view never hits this because `Field.parseFieldNode` merges
 * `Many2ManyTagsField.relatedFields`, which asks for display_name; building
 * activeFields by hand skips that step, so ask for it here.
 *
 * x2many fields that own a full editor (packaging_ids, product_barcode) have
 * their `related` replaced by `loadProductMasterSpec` right after.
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

function buildSpec(allFields, candidates) {
    const fields = {};
    const activeFields = {};
    for (const name of candidates) {
        const definition = allFields[name];
        if (definition) {
            fields[name] = definition;
            activeFields[name] = makeActiveField({
                readonly: definition.readonly,
                required: definition.required,
                onChange: !NO_ONCHANGE_TYPES.includes(definition.type),
            });
            if (X2M_TYPES.includes(definition.type)) {
                activeFields[name].related = tagRelatedSpec();
            }
        }
    }
    return { fields, activeFields };
}

/**
 * Load every `fields_get()` the page needs and assemble the model config.
 *
 * @param {Object} orm the orm service
 * @returns {Promise<{fields: Object, activeFields: Object, has: function(string): boolean}>}
 */
export async function loadProductMasterSpec(orm) {
    const models = ["product.template", ...Object.values(RELATED_MODELS)];
    const results = await Promise.all(
        models.map((model) =>
            // A model whose module is not installed must not take the page
            // down with it - treat it as "no fields" and let the intersection
            // drop the cards that depend on it.
            orm.call(model, "fields_get", []).catch(() => ({}))
        )
    );
    const byModel = Object.fromEntries(models.map((model, i) => [model, results[i]]));

    const templateFields = byModel["product.template"];
    const spec = buildSpec(templateFields, TEMPLATE_FIELDS);

    for (const [fieldName, model] of Object.entries(RELATED_MODELS)) {
        if (!spec.fields[fieldName]) {
            continue;
        }
        const relatedAll = byModel[model];
        if (!Object.keys(relatedAll).length) {
            // Model unreachable: drop the x2many rather than ship a spec the
            // server will reject.
            delete spec.fields[fieldName];
            delete spec.activeFields[fieldName];
            continue;
        }
        spec.activeFields[fieldName].related = buildSpec(relatedAll, RELATED_FIELDS[fieldName]);
        spec.activeFields[fieldName].limit = X2M_LIMIT;
    }

    // The create page gets a model of its own, restricted to the fields it
    // shows - see CREATE_PAGE for why a new record must not carry the whole
    // page's field list.
    const createSpec = buildSpec(templateFields, CREATE_FIELDS);

    return {
        ...spec,
        has: (name) => name in spec.fields,
        hasRelated: (fieldName, subName) =>
            Boolean(spec.activeFields[fieldName]?.related?.fields?.[subName]),
        create: {
            ...createSpec,
            has: (name) => name in createSpec.fields,
        },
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
