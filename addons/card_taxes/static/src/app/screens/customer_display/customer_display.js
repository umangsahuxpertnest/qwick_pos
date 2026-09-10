/** @odoo-module */

import { CustomerDisplay } from "@point_of_sale/customer_display/customer_display";
import { patch } from "@web/core/utils/patch";

console.log("Card Taxes Customer Display JS Loaded");

patch(CustomerDisplay.prototype, {
    setup() {
        super.setup();
        console.log("Card Taxes Customer Display Component Setup");
    },

    get cardTotal() {
        const order = this.props.order || this.order;
        if (!order) return "";

        const lines = order.lines || [];

        const total = Math.round(
            lines.reduce((acc, line) => acc + (line.card_price || 0), 0) * 100
        ) / 100;  // rounds to 2 decimal places

        if (this.env.utils && this.env.utils.formatCurrency) {
            return this.env.utils.formatCurrency(total);
        }

        console.log("Card Taxes totaltotaltotaltotaltotaltotal ", total);
        return total.toFixed(2);  // fallback: show 2 decimal string
    },

    get TaxTotal() {
        const order = this.props.order || this.order;
        if (!order) return "";

        const lines = order.lines || [];

        const total = Math.round(
            lines.reduce((acc, line) => acc + ((line.priceWithTax - line.priceWithOutTax) || 0), 0) * 100
        ) / 100;  // rounds to 2 decimal places

        if (this.env.utils && this.env.utils.formatCurrency) {
            return this.env.utils.formatCurrency(total);
        }

        return total.toFixed(2);  // fallback: show 2 decimal string
    }
});