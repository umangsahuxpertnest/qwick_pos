/** @odoo-module */

import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";

patch(PosStore.prototype, {
    /**
     * Same flow as core, with one addition.
     *
     * The quick-create dialog now also creates `product.packaging` and
     * `product.barcode` rows, and core only re-reads `product.product`. Those
     * two live in their own POS models - the pack-size selector reads
     * `product.packaging`, multi-barcode scanning reads `product.barcode` - so
     * without pulling them in, a pack size or extra barcode entered in the
     * dialog would do nothing until the session is reloaded.
     */
    async editProduct(product) {
        this.action.doAction(
            product
                ? "point_of_sale.product_product_action_edit_pos"
                : "point_of_sale.product_product_action_add_pos",
            {
                props: {
                    resId: product?.id,
                    onSave: async (record) => {
                        const productId = record.evalContext.id;
                        await this.data.read("product.product", [productId]);
                        await this.loadQuickProductRelations(productId);
                        this.action.doAction({ type: "ir.actions.act_window_close" });
                    },
                },
            }
        );
    },

    /**
     * Load the packagings and barcodes that belong to `productId` into the
     * running session. Best effort: a failure here costs a session reload, it
     * must never block the dialog from closing on a product that did save.
     */
    async loadQuickProductRelations(productId) {
        let related;
        try {
            related = await this.data.call("product.product", "pos_quick_product_related", [
                productId,
            ]);
        } catch (error) {
            console.warn("POS quick product: could not list related records", error);
            return;
        }
        for (const [model, ids] of Object.entries(related || {})) {
            if (!ids?.length || !this.models[model]) {
                continue;
            }
            try {
                await this.data.read(model, ids);
            } catch (error) {
                console.warn(`POS quick product: could not load ${model}`, error);
            }
        }
    },
});
