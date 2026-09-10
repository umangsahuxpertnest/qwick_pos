/** @odoo-module */

import { patch } from "@web/core/utils/patch";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
patch(ControlButtons.prototype, {
    crRemoveOrderLine(){
        const currentOrder = this.pos.get_order();
        if (currentOrder?.get_selected_orderline()){
            const selected_line = currentOrder.get_selected_orderline()
            const line= this.pos.models["cr.removed.orderline.item"].create({
                'product_id': selected_line.product_id,
                'employee_id': this.pos.get_cashier()
            }).serialize({ orm: true });
            this.pos.data.create("cr.removed.orderline.item", [line]);
            currentOrder.removeOrderline(selected_line);
        }
    }

});
