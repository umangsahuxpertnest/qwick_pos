import { patch } from "@web/core/utils/patch";
import { Navbar } from "@point_of_sale/app/navbar/navbar";
import { openCustomerDisplay } from "@point_of_sale/customer_display/utils";
import {
    openCustomerDisplayWindow,
    warmScreenCache,
} from "@pos_customer_display_auto_window/js/customer_display_window";

// Learn the screen layout up front so the first press of the button can open
// directly on the customer monitor instead of moving there a moment later.
warmScreenCache();

patch(Navbar.prototype, {
    openCustomerDisplay() {
        if (this.pos.config.customer_display_type !== "local") {
            return super.openCustomerDisplay(...arguments);
        }
        // Replaces the core 800x600 popup with a screen-sized one.
        openCustomerDisplayWindow(this.pos, this.notification);
        openCustomerDisplay(
            this.pos.getDisplayDeviceIP(),
            this.pos.config.access_token,
            this.pos.config.id,
            this.notification
        );
    },
});
