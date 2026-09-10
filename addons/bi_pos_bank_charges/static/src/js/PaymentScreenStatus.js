/** @odoo-module */

import { PaymentScreenStatus } from "@point_of_sale/app/screens/payment_screen/payment_status/payment_status";
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";

patch(PaymentScreenStatus.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
    },
    get totalBankCharge() {
        var totalBankChargeAmt = this.props.order.get_total_bank_charge()
        let orderlines = this.props.order.get_orderlines()

        if(orderlines){
            const result = orderlines.filter(isBankCharge);
            function isBankCharge(line) {
                return line.is_bankCharge == true;
            }
            if(!this.props.order.finalized){
                if(result.length > 0){
                    result[0].set_unit_price(totalBankChargeAmt)
                    result[0].price_manually_set = true;
                }
            }
        }
        return this.env.utils.formatCurrency(totalBankChargeAmt);
    }

});
