/** @odoo-module */
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { roundPrecision as round_pr } from "@web/core/utils/numbers";
import { useService } from "@web/core/utils/hooks";
import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { PosOrderline } from "@point_of_sale/app/models/pos_order_line";
import { PosPayment } from "@point_of_sale/app/models/pos_payment";
import { floatIsZero, roundPrecision } from "@web/core/utils/numbers";


patch(PosOrder.prototype, {

    setup(vals) {
        super.setup(vals);
        this.total_bank_charge = vals.total_bank_charge || 0;        
    },

    set_total_bank_charge(charge) {
        this.total_bank_charge = charge
    },
    get_total_bank_charge() {
        var self = this
        // var rounding = this.pos.currency.rounding;

        return roundPrecision(
            self.payment_ids.reduce(function (sum, paymentLine) {
                if(paymentLine){
                    if (paymentLine.is_done()) {
                        if (paymentLine.payment_method_id){
                            if(paymentLine.payment_method_id.is_bank_charge){
                                sum += paymentLine.get_curamount();
                            }
                        }
                    }
                }
                return sum;

            },0),
            this.currency.rounding
            );
    },

    get_total_without_tax() {
        return roundPrecision(
            this.lines.reduce(function (sum, line) {
                if(line.is_bankCharge){
                    return sum + 0
                }
                else{

                    return sum + line.get_price_without_tax();
                }
            }, 0),
            this.currency.rounding
        );
    },

    add_paymentline(payment_method) {
        this.assert_editable();
        if (this.electronic_payment_in_progress()) {
             console.log("models.js electronic_payment_in_progress Method => ");

            return false;
        } else {
//            let bank_charge_prod_id = this.models['product.product'].getBy('id',payment_method.bank_charge_prod_id);
//            console.log("models.js Payment Method => ", bank_charge_prod_id);


        }
    },

   
});

patch(PosOrderline.prototype, {

    setup(vals) {
        super.setup(vals);
        this.is_bankCharge = vals.is_bankCharge || false;        
    },

   
    export_for_printing() {
        const json = super.export_for_printing(...arguments);
        json.is_bankCharge = this.is_bankCharge || false;
        return json;
    }
});


patch(PosPayment.prototype, {

    setup(vals) {
        super.setup(vals);
        this.currency_amount = vals.currency_amount || 0;
        this.currency_symbol = vals.currency_symbol ;
        this.payment_method = vals.payment_method;        
    },

    set_payment_method(payment_method){
        this.payment_method = payment_method;
    },
    get_payment_method(){
        return this.payment_method;
    },
    set_curamount(currency_amount){
        this.currency_amount = currency_amount;

    },
    get_curamount() {
        return this.currency_amount
    },
    set_currency_symbol(currency_symbol){
        this.currency_symbol = currency_symbol;
    },
    
    export_for_printing() {
        const json = super.export_for_printing(...arguments);
        json.currency_amount = this.get_curamount();
        // json.currency_symbol = this.currency_symbol || this.pos.currency.symbol;
        json.payment_method = this.get_payment_method();
        return json;
    },
   

});


