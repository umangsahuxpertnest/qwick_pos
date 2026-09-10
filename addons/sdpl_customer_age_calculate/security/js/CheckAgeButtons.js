/** @odoo-module **/

import { ProductScreen } from "@point_of_sale/screens/product_screen";
import { Gui } from "@point_of_sale/gui";
import { registry } from "@web/core/registry";

export const CheckAgeButtons = (ProductScreen) =>
    class extends ProductScreen {
        constructor() {
            super(...arguments);
        }

        async display_cal_age() {
            // Show the AgeConfirmPopup
                const { confirmed } = await this.showPopup("AgeConfirmPopup", {});
            if (confirmed) {
                const age = 18; // Example age value, replace with actual logic if needed.
                if (age < 19) {
                    await this.showPopup("ConfirmPopup", {
                        title: this.env._t("Customer is verified."),
                    });
                } else {
                    this.showNotification(this.env._t("Customer is not verified."), "warning");
                }
            }
        }
    };

// Extend the ProductScreen with the new button functionality
registry.category("screens").extend("ProductScreen", CheckAgeButtons);
