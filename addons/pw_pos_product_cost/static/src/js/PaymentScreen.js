/** @odoo-module */
import { patch } from "@web/core/utils/patch";
import { ErrorPopup } from "@point_of_sale/app/errors/popups/error_popup";
import { _t } from "@web/core/l10n/translation";
import { Order } from "@point_of_sale/app/store/models";


patch(Order.prototype, {
    async pay() {
        let product_list = [];
        var RestrictLines = this.get_orderlines().filter((line) => line.price < line.product.standard_price && line.quantity > 0);
        if (this.pos.config.pw_cost_restrict && RestrictLines.length > 0) {
    const nonServiceLines = RestrictLines.filter(line => line.product.type !== 'service');
            if (nonServiceLines.length > 0) {
            const product_list = nonServiceLines.map(line => line.full_product_name);
            this.env.services.popup.add(ErrorPopup, {
                title: _t("Price Restricted"),
                body: _t(product_list.join(', ')),  // Ensure proper formatting
            });
            return false;
        } else {
            // All restricted lines are service type, allow payment
            return super.pay(...arguments);
        }
}       else {
            return super.pay(...arguments);
            }
    },
});
