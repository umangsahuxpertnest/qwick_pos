/** @odoo-module */

import { PosStore } from "@point_of_sale/app/store/pos_store";
import { SelectionPopup } from "@point_of_sale/app/utils/input_popups/selection_popup";
import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";

patch(PosStore.prototype, {
    async addLineToCurrentOrder(vals, opt = {}, configure = true) {
        if (vals.product_id && vals.product_id.packaging_ids) {
            vals.product_id.packaging_ids = vals.product_id.packaging_ids.filter((pkging) => {
                return pkging.cr_show_in_pos;
            });
        }
        const result = await super.addLineToCurrentOrder(vals, opt, configure);
        return result;
    },
});