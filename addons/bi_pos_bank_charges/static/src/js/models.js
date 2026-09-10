/** @odoo-module */
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { roundPrecision as round_pr } from "@web/core/utils/numbers";
import { useService } from "@web/core/utils/hooks";
import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { PosOrderline } from "@point_of_sale/app/models/pos_order_line";
import { PosPayment } from "@point_of_sale/app/models/pos_payment";
import { floatIsZero, roundPrecision } from "@web/core/utils/numbers";
import { roundCurrency } from "@point_of_sale/app/models/utils/currency";

patch(PosOrder.prototype, {

    setup(vals) {
        super.setup(vals);
        this.total_bank_charge = vals.total_bank_charge || 0;
    },

    set_total_bank_charge(charge) {
        this.total_bank_charge = charge
    },
    set_total_amount(charge) {
        this.amount_total = charge
    },
    set_amount_return(charge) {
        this.amount_return = charge
    },

    //    set_change(charge){
    //            let { order_sign, order_remaining: remaining } = 0;
    //
    //    },
    //
    //    set_change(charge) {
    //        const { order_remaining } = charge;
    //        return this.orderHasZeroRemaining || this.currency.isNegative(order_remaining);
    //    },

    //    set_total_bank_charge_display(charge) {
    //        this.currentOrder.amount_total += charge
    //    },
    displayTotalDue() {
        console.log("displayTotalDue", this)
        let payment_ids = this.payment_ids || [];

        for (const payment_id of payment_ids) {
            // Safely check if payment_method_id and is_bank_charge exist
            if (payment_id && payment_id.payment_method_id && payment_id.payment_method_id.is_bank_charge) {
                // Return 'amount_total' (falling back safely if 'this.raw' is undefined)
                return this.raw ? this.raw.amount_total : this.amount_total || 0;
            }
        }

        return this.get_total_with_tax() + this.get_rounding_applied();
    },
    getTotalDue() {
        console.log("getTotalDue", this)
        let payment_ids = this.payment_ids || [];

        for (const payment_id of payment_ids) {
            // Safely check if payment_method_id and is_bank_charge exist
            if (payment_id && payment_id.payment_method_id && payment_id.payment_method_id.is_bank_charge) {
                // Return 'amount_total' (falling back safely if 'this.raw' is undefined)
                return this.raw ? this.raw.amount_total : this.amount_total || 0;
            }
        }

        return this.get_total_with_tax() + this.get_rounding_applied();
    },
    get_change() {
        // console.log("get_change", this)
        let payment_ids = this.payment_ids || [];

        for (const payment_id of payment_ids) {
            // Safely check if payment_method_id and is_bank_charge exist
            if (payment_id && payment_id.payment_method_id && payment_id.payment_method_id.is_bank_charge) {
                // Return 'amount_total' (falling back safely if 'this.raw' is undefined)
                // return this.raw ? this.raw.amount_total : this.amount_total || 0;
                return 0;
            }
        }

        return this.taxTotals.order_sign * (this.taxTotals.order_change || 0.0);
    },
    get_total_bank_charge() {
        var self = this
        // var rounding = this.pos.currency.rounding;

        return roundPrecision(
            self.payment_ids.reduce(function (sum, paymentLine) {
                if (paymentLine) {
                    if (paymentLine.is_done()) {
                        if (paymentLine.payment_method_id) {
                            if (paymentLine.payment_method_id.is_bank_charge) {
                                sum += paymentLine.get_curamount();
                            }
                        }
                    }
                }
                return sum;

            }, 0),
            this.currency.rounding
        );
    },
    get_total_without_tax() {
        return roundPrecision(
            this.lines.reduce(function (sum, line) {
                // console.log("LINE ITEMS ", line)
                if (line.is_bankCharge) {
                    return sum + 0
                }
                else {

                    return sum + line.get_price_without_tax();
                }
            }, 0),
            this.currency.rounding
        );
    },

    add_paymentline(payment_method) {
        this.assert_editable();
        console.log("THIS ", this)


        if (this.electronic_payment_in_progress()) {
            console.log("models.js electronic_payment_in_progress Method => ");

            return false;
        } else {
            let bank_charge_prod_id = this.models['product.product'].getBy('id', payment_method.raw.bank_charge_prod_id);

            if (payment_method.is_bank_charge == true) {
                if (bank_charge_prod_id) {
                    const newPaymentline = this.models["pos.payment"].create({
                        pos_order_id: this,
                        payment_method_id: payment_method,
                    });
                    this.select_paymentline(newPaymentline);
                    if (this.config.cash_rounding) {
                        newPaymentline.set_amount(0);
                    }

                    const lines = this.get_orderlines() || [];
                    let total = 0
                    for (const line of lines) {

                        let lineSubtotal = line.price_subtotal;            // without tax
                        let lineSubtotalIncl = line.price_subtotal_incl;   // with tax
                        let lineTaxTotal = lineSubtotalIncl - lineSubtotal;


                        // Bank charge percentage calculation
                        let total_amount = ((line.price_subtotal) / 100) * payment_method.cahrges_amount;
                        // console.log(paymentMethod.cahrges_amount, '===========paymentMethod.cahrges_amount ')
                        // console.log(total_amount, '===========total_amount')

                        // Add bank charge to subtotal
                        let lineTotal = (line.price_subtotal) + total_amount + (lineTaxTotal);

                        console.log(lineTotal, '===========lineTotal')

                        // total += roundPrecision(lineTotal);
                        // total += roundDecimals(
                        //     parseFloat(lineTotal) || 0,
                        //     this.currency.decimal_places
                        // );
                        total += lineTotal
                    }

                    // this.taxTotals.order_to_pay = total
                    // this.taxTotals.order_total = total
                    // this.taxTotals.total_amount_currency = total
                    console.log(this.get_due(), total, '=vthis.get_due()')
                    newPaymentline.set_amount(total);
                    if (payment_method.payment_terminal) {
                        newPaymentline.set_payment_status('pending');
                    }

                    let orderlines = this.get_orderlines()


                    if (orderlines) {
                        const result = orderlines.filter(isBankCharge);

                        function isBankCharge(line) {
                            return line.is_bankCharge == true;
                        }

                    }
                    return newPaymentline;
                } else {
                    return false
                }
            } else {
                const newPaymentline = this.models["pos.payment"].create({
                    pos_order_id: this,
                    payment_method_id: payment_method,
                });

                this.select_paymentline(newPaymentline);
                if (this.config.cash_rounding) {
                    newPaymentline.set_amount(0);
                }
                newPaymentline.set_amount(this.get_due());
                console.log(this.get_due(), '0000000000001111111=================11111111111111111111111000000000000')

                if (
                    payment_method.payment_terminal ||
                    payment_method.payment_method_type === "qr_code"
                ) {
                    newPaymentline.set_payment_status("pending");
                }
                return newPaymentline;
            }
        }
    },
    export_for_printing() {
        const json = super.export_for_printing(...arguments);
        json.total_bank_charge = this.get_total_bank_charge() || [];
        return json;
    },

});

patch(PosOrderline.prototype, {

    setup(vals) {
        super.setup(vals);
        this.is_bankCharge = vals.is_bankCharge || false;
    },

    set_is_bankCharge(is_bankCharge) {
        this.is_bankCharge = is_bankCharge;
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
        this.currency_symbol = vals.currency_symbol;
        this.payment_method = vals.payment_method;
    },

    set_payment_method(payment_method) {
        this.payment_method = payment_method;
    },
    get_payment_method() {
        return this.payment_method;
    },
    set_curamount(currency_amount) {
        this.currency_amount = currency_amount;

    },


    get_curamount() {
        return this.currency_amount
    },
    set_currency_symbol(currency_symbol) {
        this.currency_symbol = currency_symbol;
        //        this.trigger('change',this);
    },

    export_for_printing() {
        const json = super.export_for_printing(...arguments);
        json.currency_amount = this.get_curamount();
        // json.currency_symbol = this.currency_symbol || this.pos.currency.symbol;
        json.payment_method = this.get_payment_method();
        return json;
    },


});

