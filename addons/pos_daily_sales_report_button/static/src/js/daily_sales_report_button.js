/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";

patch(ControlButtons.prototype, {
    async clickDailySalesReport() {
        // Reuse the Shift / Z-Report format + logic already defined in
        // bi_pos_closed_session_reports. Its clickPrintSessionReport() prints
        // the CURRENT session (this.pos.session.id) and respects the configured
        // z_report_selection (pdf / receipt / both).
        if (typeof this.clickPrintSessionReport === "function") {
            return this.clickPrintSessionReport();
        }
        this.notification.add(
            _t("The Shift / Z-Report module is not available."),
            { type: "danger" }
        );
    },
});
