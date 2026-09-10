/** @odoo-module */

import { patch } from "@web/core/utils/patch";
import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";

// Auto open the cash drawer when the cashier picks a CASH payment method on the
// payment screen. Re-uses the exact same logic as the "Open Cash Drawer" button
// (PosStore.openCashbox -> the local counter agent on http://localhost:8090).
//
// Gated by two POS config flags:
//   - allow_open_cash_d            : the feature must be enabled at all
//   - auto_open_cash_drawer_on_cash: the auto-on-cash behaviour specifically
patch(PaymentScreen.prototype, {
    async addNewPaymentLine(paymentMethod) {
        const added = await super.addNewPaymentLine(...arguments);

        const cfg = this.pos.config;
        const isCash =
            paymentMethod &&
            (paymentMethod.type === "cash" || paymentMethod.is_cash_count);

        // Only pulse the drawer when the line was actually added and this is
        // a cash payment with the feature switched on.
        if (added !== false && isCash && cfg.allow_open_cash_d && cfg.auto_open_cash_drawer_on_cash) {
            // Fire-and-forget: openCashbox never throws to the cashier, it shows
            // its own non-blocking notice if the agent isn't running.
            this.pos.openCashbox();
        }

        return added;
    },
});
