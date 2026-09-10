/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";

// 🧩 Patch ControlButtons directly
patch(ControlButtons.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
        this.notification = useService("notification");
    },

    async reloadthepage() {
        try {
            this.notification.add("Refreshing POS...", { type: "info" });
            window.location.reload();
        } catch (error) {
            console.error("POS reload failed:", error);
            this.notification.add("Failed to reload POS.", { type: "danger" });
        }
    },
});
