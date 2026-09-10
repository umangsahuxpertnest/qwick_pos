/** @odoo-module */
import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";
import { OrderWidget } from "@point_of_sale/app/generic_components/order_widget/order_widget";
import { roundPrecision as round_pr } from "@web/core/utils/numbers";
import { usePos } from "@point_of_sale/app/store/pos_hook";

patch(OrderWidget.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
    },
    get showCost() {
        return this.pos.config.pw_allow_product_cost;
    },
    get getProductCost() {
        const selectedOrderline = this.pos.get_order().get_selected_orderline();
        if (selectedOrderline) {
            return selectedOrderline.product_id.standard_price;
        } else {
            return 0.0;
        }
    }
});
