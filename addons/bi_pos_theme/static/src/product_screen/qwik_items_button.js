/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { SelectCreateDialog } from "@web/views/view_dialogs/select_create_dialog";
import { FormViewDialog } from "@web/views/view_dialogs/form_view_dialog";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { AlertDialog, ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { useState } from "@odoo/owl";

/**
 * The Product Master create page, when this database has it.
 *
 * pos_product_master publishes {Dialog, loadSpec} here when its assets are in
 * the bundle, which only happens where it is installed. Looked up rather than
 * imported on purpose - see the note on `depends` in __manifest__.py: a static
 * import would make the whole theme fail to load on every database without
 * that module. Null means "fall back to the form view".
 */
function productMasterCreator() {
    return registry.category("product_master_components").get("creator", null);
}

/**
 * The two views the picker uses, resolved once per POS session.
 *
 * They cannot be passed down from python the way a backend action passes its
 * view ids: the POS boots from `pos.session` loaded data, and nothing in that
 * payload carries an arbitrary view id. Reading them out of `ir.model.data`
 * costs one RPC the first time the button is pressed and is cached for the
 * rest of the session. Every consumer treats `false` as "not found" and falls
 * back to the default view, so a missing/renamed xmlid degrades to the old
 * behaviour instead of breaking the button.
 */
const QWIK_VIEW_XMLIDS = ["qwik_items_product_list_view", "qwik_item_product_form_view"];
let qwikViewIdsPromise = null;

function loadQwikViewIds(orm) {
    if (!qwikViewIdsPromise) {
        qwikViewIdsPromise = orm
            .searchRead(
                "ir.model.data",
                [
                    ["module", "=", "bi_pos_theme"],
                    ["name", "in", QWIK_VIEW_XMLIDS],
                ],
                ["name", "res_id"]
            )
            .then((rows) => ({
                list: rows.find((r) => r.name === QWIK_VIEW_XMLIDS[0])?.res_id || false,
                form: rows.find((r) => r.name === QWIK_VIEW_XMLIDS[1])?.res_id || false,
            }))
            .catch(() => ({ list: false, form: false }));
    }
    return qwikViewIdsPromise;
}

/**
 * A bulk selection (the header "select all" checkbox, or "select all N
 * records") reports every ticked row in one go. In auto-add mode that would
 * silently push a whole page of products onto the order, so anything above
 * this many at once asks first. Individual taps never reach it, even when two
 * of them land in the same render frame.
 */
const AUTO_ADD_CONFIRM_THRESHOLD = 5;

/**
 * SelectCreateDialog with the QwikPOS skin and two behaviour changes.
 *
 * Skin: the template (bi_pos_theme.QwikItemsDialog in qwik_items_button.xml, a
 * primary inherit of web.SelectCreateDialog) tags .modal-content with
 * `qwik-items-dialog` so the "Qwik Items picker" section of
 * scss/qwikpos_theme.scss can restyle the embedded list without touching any
 * other SelectCreateDialog in the app.
 *
 * Behaviour:
 *  - `listViewId` swaps the stock product.product list for the trimmed one in
 *    views/qwik_items_views.xml.
 *  - Auto add (on by default): ticking a row - or tapping it - creates the
 *    order line there and then and leaves the dialog open, instead of building
 *    a selection that only becomes lines once "Add to Order" is pressed.
 *    Turning the switch off restores exactly the core select-then-confirm flow.
 */
export class QwikItemsDialog extends SelectCreateDialog {
    static template = "bi_pos_theme.QwikItemsDialog";
    static props = {
        ...SelectCreateDialog.props,
        // Adds one product to the current order. Resolves with its display
        // name (used for the feedback line) or false if it could not be added.
        onQuickAdd: { type: Function, optional: true },
        // Opens the new-item form. Resolves with {name} or false.
        onCreateItem: { type: Function, optional: true },
        listViewId: { type: [Number, { value: false }], optional: true },
    };

    setup() {
        super.setup();

        this.ui = useState({
            autoAdd: true,
            addedCount: 0,
            feedback: "",
            // Bumped after a create so the embedded View remounts and the new
            // product shows up in the list it was created from.
            reloadKey: 1,
        });
        // Taps arrive faster than a line takes to create, and each one is a
        // separate selection event. Chaining them keeps the order in the order
        // they were tapped instead of dropping the ones that land mid-await.
        this.addQueue = Promise.resolve();

        // baseViewProps is a plain object read by the `viewProps` getter on
        // every render, so replacing the two handlers here is enough - core
        // still owns everything else it puts in there.
        this.baseViewProps.onSelectionChanged = (resIds) => {
            const previous = this.state.resIds;
            this.state.resIds = resIds;
            if (this.ui.autoAdd) {
                this.quickAdd(resIds.filter((id) => !previous.includes(id)));
            }
        };

        // Core maps a tap on the row body to "select this one and close". In
        // auto-add mode that is the same gesture as ticking the box, minus the
        // closing: the cashier is adding items one after another.
        this.baseViewProps.selectRecord = (resId) => {
            if (this.ui.autoAdd) {
                this.quickAdd([resId]);
            } else {
                this.select([resId]);
            }
        };
    }

    get viewProps() {
        const props = super.viewProps;
        if (props.type === "list" && this.props.listViewId) {
            props.viewId = this.props.listViewId;
        }
        return props;
    }

    get canQuickAdd() {
        return Boolean(this.props.onQuickAdd);
    }

    /** The footer's primary button means two different things per mode. */
    get primaryLabel() {
        return this.ui.autoAdd ? "Done" : "Add to Order";
    }

    get primaryDisabled() {
        return !this.ui.autoAdd && this.state.resIds.length === 0;
    }

    onPrimaryClick() {
        if (this.ui.autoAdd) {
            // Lines already exist; nothing left to confirm.
            this.props.close();
        } else {
            this.select(this.state.resIds);
        }
    }

    toggleAutoAdd() {
        this.ui.autoAdd = !this.ui.autoAdd;
        this.ui.feedback = "";
    }

    /**
     * Turn resIds into order lines immediately, one at a time so a failure on
     * one product does not swallow the rest.
     */
    quickAdd(resIds) {
        if (!resIds.length || !this.canQuickAdd) {
            return this.addQueue;
        }
        this.addQueue = this.addQueue
            .catch(() => {})
            .then(() => this._quickAdd(resIds));
        return this.addQueue;
    }

    async _quickAdd(resIds) {
        if (resIds.length > AUTO_ADD_CONFIRM_THRESHOLD) {
            const confirmed = await new Promise((resolve) => {
                this.dialogService.add(
                    ConfirmationDialog,
                    {
                        title: "Add to order",
                        body: `Add ${resIds.length} items to the current order?`,
                        confirmLabel: "Add all",
                        confirm: () => resolve(true),
                        cancel: () => resolve(false),
                    },
                    { onClose: () => resolve(false) }
                );
            });
            if (!confirmed) {
                return;
            }
        }

        let lastName = "";
        let added = 0;
        for (const resId of resIds) {
            const name = await this.props.onQuickAdd(resId);
            if (name) {
                lastName = name;
                added++;
            }
        }
        if (added) {
            this.ui.addedCount += added;
            this.ui.feedback = added === 1 ? `${lastName} added` : `${added} items added`;
        }
        this.clearSelection();
    }

    /**
     * In auto-add mode a tick is an action, not a selection, so it must not
     * stick: as soon as anything is selected the list swaps its search bar for
     * the "N selected" box, and searching is exactly what the cashier does
     * between two taps. There is no controller handle to reach from here, so
     * this presses core's own Unselect All - if that button ever moves, the
     * only cost is the tick staying put, which is where we started.
     */
    clearSelection() {
        document.querySelector(".qwik-items-dialog .o_list_unselect_all")?.click();
    }

    /**
     * "New Item". Core's version closes the picker before the form even opens;
     * here the picker stays put so the cashier can carry on adding, and the
     * list is refreshed so the product they just created is visible in it.
     */
    async createEditRecord() {
        if (!this.props.onCreateItem) {
            return super.createEditRecord();
        }
        const created = await this.props.onCreateItem();
        if (created) {
            this.ui.addedCount++;
            this.ui.feedback = `${created.name} created and added`;
            this.ui.reloadKey++;
        }
    }
}

patch(ControlButtons.prototype, {
    setup() {
        super.setup();
        this.dialog = useService("dialog");
        this.orm = useService("orm");
        this.pos = usePos();
    },

    async onClickQwikProductList() {
        const viewIds = await loadQwikViewIds(this.orm);

        this.dialog.add(QwikItemsDialog, {
            title: "Qwik Items",
            resModel: "product.product",
            noCreate: false,
            multiSelect: true,
            listViewId: viewIds.list,
            domain: [
                ["sale_ok", "=", true],
                ["available_in_pos", "=", true],
                "|",
                    ["categ_id.qwik_items", "=", true],       // 👈 boolean on product.category
                    ["pos_categ_ids.qwik_items", "=", true],  // 👈 boolean on pos.category
            ],
            context: { search_default_available_in_pos: 1 },
            // Used when auto add is switched off: the old select-then-confirm
            // flow, which closes the dialog once the lines are created.
            onSelected: async (resIds) => {
                for (const productId of resIds) {
                    await this.addProductToOrder(productId);
                }
            },
            onQuickAdd: (productId) => this.addProductToOrder(productId),
            onCreateItem: () => this.createQwikItem(viewIds.form),
        });
    },

    /**
     * "New Item": the Product Master create page in a dialog.
     *
     * The same component the back-office Product Master page mounts for "New
     * product", with Odoo's own RelationalModel behind it - so the defaults,
     * the whole onchange chain (hn_utility's Cost -> Markup % -> Sale Price)
     * and every module's create() override run exactly as they do there.
     * Creating an item at the register and creating one in the back office are
     * then the same screen and the same code.
     *
     * Resolves with {name} when a product was created, false otherwise, so the
     * picker knows whether to refresh its list.
     *
     * Where that page is not available - module not installed, or its spec
     * failed to load - this falls back to the trimmed form view in
     * views/qwik_items_views.xml rather than losing the button.
     */
    async createQwikItem(formViewId) {
        const context = this.qwikCreateContext();
        const creator = productMasterCreator();
        let spec = null;

        if (creator) {
            try {
                // Field list + activeFields, intersected with fields_get -
                // same call the back-office page makes on mount.
                spec = (await creator.loadSpec(this.orm)).create;
            } catch (error) {
                console.error("Qwik Items: Product Master spec unavailable", error);
            }
        }

        if (!spec) {
            return this.createQwikItemFromForm(formViewId, context);
        }

        return new Promise((resolve) => {
            let created = false;
            this.dialog.add(
                creator.Dialog,
                {
                    spec,
                    context,
                    onCreated: async (templateId) => {
                        created = true;
                        resolve(await this.addTemplateToOrder(templateId));
                    },
                },
                { onClose: () => !created && resolve(false) }
            );
        });
    },

    /**
     * Defaults every item created from the register needs.
     *
     * The POS category matters most: the picker's domain is
     * `categ_id.qwik_items OR pos_categ_ids.qwik_items`, so an item created
     * outside a flagged category would not come back in the list it was
     * created from. When the store has exactly one flagged category there is
     * nothing to choose, so it is filled in.
     */
    qwikCreateContext() {
        const qwikCategIds = (this.pos.models["pos.category"]?.getAll() || [])
            .filter((categ) => categ.qwik_items)
            .map((categ) => categ.id);

        const context = {
            default_available_in_pos: true,
            default_sale_ok: true,
            default_is_storable: true,
        };
        if (qwikCategIds.length === 1) {
            context.default_pos_categ_ids = qwikCategIds;
        }
        return context;
    },

    /**
     * Fallback path: the trimmed product.template form from
     * views/qwik_items_views.xml, used only when the Product Master spec could
     * not be loaded.
     *
     * It carries `default_is_manual_price`, which the create page does not
     * need - that page reads the user's intent after the save and writes the
     * flag itself (`applyManualPriceFlag`), while this plain form would let
     * hn_utility's list_price compute store 0.00 over the typed price whenever
     * Cost is left at 0.
     */
    async createQwikItemFromForm(formViewId, baseContext) {
        const context = { ...baseContext, default_is_manual_price: true };

        return new Promise((resolve) => {
            let saved = false;
            this.dialog.add(
                FormViewDialog,
                {
                    resModel: "product.template",
                    viewId: formViewId || false,
                    title: "New Qwik Item",
                    context,
                    size: "lg",
                    onRecordSaved: async (record) => {
                        saved = true;
                        resolve(await this.addTemplateToOrder(record.resId));
                    },
                },
                { onClose: () => !saved && resolve(false) }
            );
        });
    },

    /**
     * product.template -> its variant -> an order line. The variant id is read
     * back from the server rather than off the saved record: how a many2one
     * datapoint is shaped has changed between 18.0 builds, the id has not.
     */
    async addTemplateToOrder(templateId) {
        if (!templateId) {
            return false;
        }
        const [tmpl] = await this.orm.read("product.template", [templateId], [
            "product_variant_id",
            "display_name",
        ]);
        const variantId = tmpl?.product_variant_id?.[0] || tmpl?.product_variant_id?.id;
        if (!variantId) {
            this.dialog.add(AlertDialog, {
                title: "Product Created",
                body: `${tmpl?.display_name || "The product"} was created but has no variant to sell yet.`,
            });
            return false;
        }
        const name = await this.addProductToOrder(variantId);
        return name ? { name } : false;
    },

    /**
     * Adds one product.product to the running order.
     *
     * Returns its display name on success (the picker shows it as feedback),
     * false on failure - it must never throw, or one bad product would abort
     * the whole batch behind it.
     */
    async addProductToOrder(productId) {
        const order = this.pos.get_order();
        if (!order) {
            this.dialog.add(AlertDialog, {
                title: "Error",
                body: "❌ No active order found.",
            });
            return false;
        }

        // ✅ Get product from POS memory (new API in Odoo 18)
        let product = this.pos.models["product.product"]?.get(productId);

        if (!product) {
            // Not in the POS cache - a product created from the picker never
            // is. `data.read` loads it with the field list the POS itself
            // uses (taxes, uom, categories...) and registers it in
            // pos.models, which a bare orm.read + insert of four fields does
            // not: the line would then price and tax itself wrongly.
            try {
                await this.pos.data.read("product.product", [productId]);
                // Same follow-up the product screen does after loading a
                // product from the DB: without it a product carrying attribute
                // lines has no attribute cache and configuring it throws.
                await this.pos.processProductAttributes();
            } catch (error) {
                console.error("Qwik Items: failed to load product", productId, error);
            }
            product = this.pos.models["product.product"]?.get(productId);
        }

        if (!product) {
            this.dialog.add(AlertDialog, {
                title: "Product Not Found",
                body: `❌ Product could not be loaded (ID: ${productId}).`,
            });
            return false;
        }

        try {
            // ✅ Odoo 18 way
            await this.pos.addLineToCurrentOrder(
                { product_id: product, product_tmpl_id: product.product_tmpl_id },
                { price_unit: product.lst_price }
            );
            return product.display_name || product.name || "Item";
        } catch (error) {
            console.error("Add Product Error:", error);
            this.dialog.add(AlertDialog, {
                title: "Error",
                body: `❌ Failed to add product (ID: ${productId}). Check console for details.`,
            });
            return false;
        }
    },
});
