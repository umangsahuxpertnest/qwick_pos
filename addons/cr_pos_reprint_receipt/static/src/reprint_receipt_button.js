import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { patch } from "@web/core/utils/patch";

patch(ControlButtons.prototype, {
    /**
     * Open the Orders screen filtered to paid orders so the cashier can search,
     * select and reprint the receipt of a previous order. The native
     * TicketScreen "Print Receipt" action reuses the exact same OrderReceipt
     * component as the original print, so the duplicate matches the original
     * format and no new order is created.
     */
    clickReprintReceipt() {
        // When triggered from the "Actions" dialog, close it before navigating.
        this.props.close?.();
        this.pos.showScreen("TicketScreen", {
            stateOverride: {
                filter: "SYNCED",
            },
        });
    },
});
