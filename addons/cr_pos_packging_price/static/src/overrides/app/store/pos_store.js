/** @odoo-module */

import { PosStore } from "@point_of_sale/app/store/pos_store";
import { SelectionPopup } from "@point_of_sale/app/utils/input_popups/selection_popup";
import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";
import {
    makeAwaitable,
} from "@point_of_sale/app/store/make_awaitable_dialog";

patch(PosStore.prototype, {


    async addLineToCurrentOrder(vals, opt = {}, configure = true) {
        const order = this.get_order();
        const selectionList = vals.product_id.packaging_ids.map((pkging,index) => ({
                    id: pkging.id,
                    label: `${pkging.name} - ${this.env.utils.formatCurrency(pkging.list_price)}`,
                    price: pkging.list_price,
                    item: pkging,
        }));

        if (!vals.cr_package_id && selectionList.length > 0) {
            selectionList.push({
                id: 'default',
                label: `Default - ${this.env.utils.formatCurrency(vals.product_id.get_price(order.pricelist_id, 1))}`,
                price:vals.product_id.get_price(order.pricelist_id, 1),
                item: 'default',
            })

            const filteredSelectionList = selectionList.filter((pkg) => pkg.item === 'default' || pkg.price > 0)

            const payload = await makeAwaitable(this.dialog, SelectionPopup, {
                title: _t("Select the package"),
                list: filteredSelectionList,
            });
            if (!payload) {
                return;
            }
            if (payload !== 'default') {
                vals.price_unit = payload.list_price / payload.qty
                vals.qty = payload.qty
                opt.merge = false;
                vals.cr_package_id = payload
            }
        }
        // this.singleClick = setTimeout(() => {
        //     this.get_order().uiState.selected_orderline_uuid = null;
        //     // this.get_order()?.deselect_orderline();
        // }, 300);
        const result = await super.addLineToCurrentOrder(vals, opt, configure);

        // Force the exact pack unit price after line creation/merge.
        // setUnitPrice rounds to "Product Price" precision (2 dp) which makes
        // 17/12 = 1.42 -> 1.42 * 12 = 17.04. Direct assignment bypasses that
        // rounding so the subtotal lands on the pack's exact Sale Price.
        if (vals.cr_package_id && vals.cr_package_id.qty) {
            const exactPU = vals.cr_package_id.list_price / vals.cr_package_id.qty;
            const targetLine = order.get_selected_orderline();
            if (targetLine && targetLine.cr_package_id &&
                targetLine.cr_package_id.id === vals.cr_package_id.id) {
                targetLine.price_unit = exactPU;
                if (typeof order.recomputeOrderData === "function") {
                    order.recomputeOrderData();
                }
            }
        }

        return result;
    },
    addLineToOrder(vals, order, opts = {}, configure = true) {
        this.get_order()?.deselect_orderline();
        super.addLineToOrder(vals, order, opts, configure);
        this.get_order()?.deselect_orderline();
        // order.select_orderline(line);        
    }
    // selectOrderLine(order, line) {
    //     super.selectOrderLine(...arguments);
    //     this.singleClick = setTimeout(() => {
    //         this.get_order().uiState.selected_orderline_uuid = null;
    //     }, 300);
    // },

});