import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { patch } from "@web/core/utils/patch";
import { TextInputPopup } from "@cr_pos_in_house_order/app/custom_popup/text_input_popup";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";

// Utility function for delay
const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

patch(ControlButtons.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
        this.dialog = useService("dialog");
        this.notification = useService("notification");
        this.orm = useService("orm");
        // Check pending ORM calls immediately if POS is loaded
        if (this.pos?.config) {
            this.checkPendingOrmCall();
        }
    },

    async orderDone(order) {
        // Finalize the order and reset UI
        order.uiState = order.uiState || {};
        order.uiState.screen_data = { value: "" };
        order.uiState.locked = true;
        this.pos.add_new_order();
        this.pos.showScreen("ProductScreen");
    },

    async checkPendingOrmCall() {
        const pending = sessionStorage.getItem("pending_in_house_order");
        if (!pending) return;

        const { uuid, in_house_comment } = JSON.parse(pending);
        try {
            await this.orm.call("pos.order", "set_in_house_state", [uuid, in_house_comment]);
            sessionStorage.removeItem("pending_in_house_order");
            this.notification.add(_t("Order state updated successfully."), { type: "success" });
        } catch (error) {
            console.error("Pending ORM Error:", error);
            this.notification.add(_t("Failed to update order state. Please try again."), {
                type: "danger",
            });
        }
    },

    async onClickPopupSingleField() {
        // Validate POS session
        if (!this.pos?.config) {
            this.notification.add(_t("POS session is not fully loaded. Please try again."), {
                type: "danger",
            });
            return;
        }

        const order = this.pos.get_order();
        if (!order || order.finalized || order.state !== "draft") {
            this.notification.add(_t("The current order is finalized or not in draft state. Please start a new order."), {
                type: "danger",
            });
            return;
        }

        const orderLines = order.get_orderlines();
        if (orderLines.length === 0) {
            this.notification.add(_t("No products in the order. Please add at least one product."), {
                type: "danger",
            });
            return;
        }

        // Collect comment input
        const customer_details = await new Promise((resolve) => {
            this.dialog.add(TextInputPopup, {
                title: _t("Enter The Comment"),
                getPayload: resolve,
            });
        });

        if (!customer_details?.in_house_comment) return;

        const { in_house_comment } = customer_details;

        // Update order
        order.in_house_comment = in_house_comment;
        order.state = "in_house";
        orderLines.forEach((line) => line.set_unit_price(0));

        // Validate cash payment method (optional, since no payment is needed)
        const cashPaymentMethod = this.pos.config.payment_method_ids.find((pm) => pm.name === "Cash");
        if (!cashPaymentMethod) {
            this.notification.add(_t("No cash payment method found. Please configure a cash payment method."), {
                type: "danger",
            });
            return;
        }

        // Finalize order and sync with backend
        try {
            // Log order data for debugging
            console.log("Order before push:", order.serialize());

            // Push order to backend
            await this.pos.push_single_order(order);
            this.notification.add(_t("Order created successfully."), { type: "success" });

            await delay(2000); // 2-second delay

            // Update order state in backend
            await this.orm.call("pos.order", "set_in_house_state", [order.pos_reference, in_house_comment]);

        } catch (error) {
            console.error("Order Sync or ORM Error:", error);
            this.notification.add(_t("Failed to create or update order. Please try again."), {
                type: "danger",
            });
            // Store pending ORM call as fallback
            sessionStorage.setItem("pending_in_house_order", JSON.stringify({
                uuid: order.name,
                in_house_comment,
            }));
            return;
        }

        // Clean up storage
        sessionStorage.removeItem("pending_in_house_order");

        // Reset UI
        await this.orderDone(order);
    },
});