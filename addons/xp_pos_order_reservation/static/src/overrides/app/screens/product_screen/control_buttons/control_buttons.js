/** @odoo-module */

import { _t } from "@web/core/l10n/translation";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";

patch(ControlButtons.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
        this.dialog = useService("dialog");
        this.notification = useService("notification");
        this.orm = useService("orm");
    },

    async reserveOrder() {
        const order = this.pos.get_order();

        if (!order) {
            this.notification.add(_t("No active order found."), { type: "danger" });
            return;
        }

        const orderLines = order.get_orderlines();
        if (orderLines.length === 0) {
            this.notification.add(
                _t("No products in the order. Please add at least one product."),
                { type: "danger" }
            );
            return;
        }

        try {
            // Push to backend
            await this.pos.push_single_order(order);


            console.log(order);

            if (order) {
                // Call backend method (your custom one)
                await this.orm.call("pos.order", "set_reserved_state", [order.id]);
                console.log(order);

                this.notification.add(_t("Order reserved successfully."), {
                    type: "success",
                });

                // Start a fresh new order
                this.pos.add_new_order();
            } else {
                this.notification.add(_t("Order not found on server."), {
                    type: "danger",
                });
            }
        } catch (error) {
            console.error("Reserve Error stack:", error?.stack || error);

            console.error("Reserve Error:", error);
            this.notification.add(
                _t("An error occurred whil11111111111111111111111111e reserving the order."),
                { type: "danger" }
            );
        }
    },
});
