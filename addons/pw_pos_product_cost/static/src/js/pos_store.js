import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";

patch(PosStore.prototype, {
    // @Override
    async pay() {
        let product_list = "";
        const currentOrder = this.get_order();
        var lowPriceLines = currentOrder.lines.filter((line) => ((line.price_unit < line.product_id.standard_price) && line.product_id.type != "service"));
        // var lowPriceLines = currentOrder.lines.filter((line) => line.price_unit < line.product_id.standard_price);
        // ('consu', "Goods"),
        // ('service', "Service"),
        // ('combo', "Combo"),
        currentOrder.lines.map((line) => console.log(line.price_unit,line.product_id.standard_price,line.product_id.type));
        console.log("LOW PRICE ITEMS ",lowPriceLines)
        if (this.config.pw_cost_restrict && lowPriceLines.length > 0) {
            lowPriceLines.forEach(function(line) {
                product_list += line.product_id.display_name + 'Cost is : ' +line.product_id.standard_price +'\n';
            });
            this.dialog.add(AlertDialog, {
                title: _t("Price Restricted"),
                body: _t(product_list.toString()),
            });
            return false
        }
        return super.pay(...arguments);
    }
});
