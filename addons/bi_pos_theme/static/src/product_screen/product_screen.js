/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { SelectCreateDialog } from "@web/views/view_dialogs/select_create_dialog";
import { useService } from "@web/core/utils/hooks";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";

patch(ControlButtons.prototype, {
    setup() {
        super.setup();
        this.dialog = useService("dialog");
        this.orm = useService("orm");
        this.pos = usePos();
    },

    async onClickProductList() {
        this.dialog.add(SelectCreateDialog, {
            resModel: "product.product",
            noCreate: true,
            multiSelect: true,
            domain: [
                ["sale_ok", "=", true],
                ["available_in_pos", "=", true],
            ],
            context: { search_default_available_in_pos: 1 },
            onSelected: async (resIds) => {
                for (const productId of resIds) {
                    await this.addProductToOrder(productId);
                }
            },
        });
    },

    async addProductToOrder(productId) {
        const order = this.pos.get_order();
        if (!order) {
            this.dialog.add(AlertDialog, {
                title: "Error",
                body: "❌ No active order found.",
            });
            return;
        }

        // ✅ Get product from POS memory (new API in Odoo 18)
        let product = this.pos.models["product.product"]?.get(productId);

        if (!product) {
            // fallback: fetch from backend
            const [productData] = await this.orm.read(
                "product.product",
                [productId],
                ["id", "display_name", "lst_price", "product_tmpl_id"]
            );

            if (!productData) {
                this.dialog.add(AlertDialog, {
                    title: "Product Not Found",
                    body: `❌ Product could not be found (ID: ${productId}).`,
                });
                return;
            }

            // insert into pos models
            this.pos.models["product.product"].insert(productData);
            product = this.pos.models["product.product"].get(productId);
        }

        if (!product) {
            this.dialog.add(AlertDialog, {
                title: "Error",
                body: `⚠️ Still could not load product (ID: ${productId}).`,
            });
            return;
        }

        try {
            // ✅ Odoo 18 way
            await this.pos.addLineToCurrentOrder(
                { product_id: product, product_tmpl_id: product.product_tmpl_id },
                { price_unit: product.lst_price }
            );


        } catch (error) {
            console.error("Add Product Error:", error);
            this.dialog.add(AlertDialog, {
                title: "Error",
                body: `❌ Failed to add product (ID: ${productId}). Check console for details.`,
            });
        }
    },
});
