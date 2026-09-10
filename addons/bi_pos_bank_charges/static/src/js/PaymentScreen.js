/** @odoo-module */
import { OrderWidget } from "@point_of_sale/app/generic_components/order_widget/order_widget";

import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { AlertDialog, ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { Component, onMounted, useState, reactive, onWillRender } from "@odoo/owl";

/** @odoo-module */
//import { OrderWidget } from "@point_of_sale/app/generic_components/order_widget/order_widget";
//import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
//import { Order } from "@point_of_sale/app/store/models";
//import { patch } from "@web/core/utils/patch";
//import { usePos } from "@point_of_sale/app/store/pos_hook";
//import { _t } from "@web/core/l10n/translation";
//import { useService } from "@web/core/utils/hooks";
//import { AlertDialog, ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
//import { Component, onMounted, useState, reactive, onWillRender } from "@odoo/owl";

//getTotalDue() {
//        return this.taxTotals.order_sign * this.taxTotals.order_total;
//    }

patch(PaymentScreen.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
        this.dialog = useService("dialog");

    },
    async click_back() {
        let self = this;
        console.log(this)
        let orderlines = this.currentOrder.get_orderlines()
        if (orderlines) {
            const result = orderlines.filter(isBankCharge);
            function isBankCharge(line) {
                return line.is_bankCharge == true;
            }
            if (result.length > 0) {
                const { confirmed } = await this.dialog.add(AlertDialog, {
                    title: _t('Cancel Payment ?'),
                    body: _t('If you go back to product screen bank charge line will be remove'),
                });
                if (confirmed) {
                    const BnkPayment = this.paymentLines.filter(isBankChargePayment);
                    function isBankChargePayment(line) {
                        self.currentOrder.remove_paymentline(line)
                    }
                    this.currentOrder.removeOrderline(result[0])
                    this.pos.showScreen("ProductScreen");
                }
            } else {
                this.pos.showScreen("ProductScreen");
            }
        }
    },

    // updateSelectedPaymentline(paymentMethod) {
    //     console.log("PAYMENT METHOD UPDATED")
    // },

    async addNewPaymentLine(paymentMethod) {

        // console.log(paymentMethod, "paymentMethod")
        // console.log("paymentMethod SELECTED", this.paymentLines)
        // original function: click_paymentmethods
        if (paymentMethod.is_bank_charge) {

            let addedPaymentLines = this.paymentLines

            for (let line of addedPaymentLines) {
                if (line.payment_method_id.name == paymentMethod.name) {
                    this.dialog.add(AlertDialog, {
                        title: _t('Already Added'),
                        body: _t('Payment method is already added'),
                    });
                    return;
                }
            }
            // console.log("Payment Method => ", paymentMethod);
            //        console.log("bank_charge_prod_id => ", this.currentOrder);

            let result = this.currentOrder.add_paymentline(paymentMethod);
            if (result) {
                let total = 0;

                let orderlines = this.pos.get_order().get_orderlines();
                const lines = this.pos.get_order().get_orderlines() || [];
                total = 0
                for (const line of lines) {

                    let lineSubtotal = line.price_subtotal;            // without tax
                    let lineSubtotalIncl = line.price_subtotal_incl;   // with tax
                    let lineTaxTotal = lineSubtotalIncl - lineSubtotal;


                    // Bank charge percentage calculation
                    let total_amount = ((line.price_subtotal) / 100) * paymentMethod.cahrges_amount;
                    // console.log(paymentMethod.cahrges_amount, '===========paymentMethod.cahrges_amount ')
                    // console.log(total_amount, '===========total_amount')

                    // Add bank charge to subtotal
                    let lineTotal = (line.price_subtotal) + total_amount + (lineTaxTotal);


                    total += this.env.utils.roundCurrency(lineTotal);
                }
                let bank_charge_prod = this.env.services.pos.data.models['product.product']
                    .getBy('id', paymentMethod.raw.bank_charge_prod_id);
                // console.log(paymentMethod.raw.bank_charge_prod_id, '=paymentMethod.raw.bank_charge_prod_id=paymentMethod.raw.bank_charge_prod_id=paymentMethod.raw.bank_charge_prod_id')

                let pos_order_id_data = this.env.services.pos.data.models['pos.order']
                    .getBy('id', this.selectedPaymentLine.pos_order_id.id);

                if (paymentMethod.raw?.cahrges_type == "percentage") {   // fixed typo
                    this.currentOrder.getTotalDue = function () {
                        return total;
                    };

                    // console.log(total, '===========total')

                    let bank_charge_amount = result.get_amount();
                    // console.log(bank_charge_amount, '===========bank_charge_amount')
                    bank_charge_amount = ((paymentMethod.cahrges_amount * bank_charge_amount) / 100);
                    // console.log(bank_charge_amount, '===========bank_charge_amount')
                    let a = this.env.utils.roundCurrency(total);
                    console.log('a===========', a)
                    //                this.selectedPaymentLine.set_curamount(a);

                    // await result.set_amount(a);
                    // console.log(this.selectedPaymentLine, '===========================================')
                    console.log(this.selectedPaymentLine.pos_order_id.getTotalDue(), '===============getTotalDue============================')
                    //                this.selectedPaymentLine.set_change(a);
                    // await this.selectedPaymentLine.pos_order_id.set_total_amount(a);
                    // this.numberBuffer.reset();




                }

                // this.numberBuffer.reset();
                return true;
            }
            else {
                console.log("Fallback bank_charge_prod_id => ", paymentMethod.raw.bank_charge_prod_id);

                let bank_charge_prod = this.env.services.pos.data.models['product.product']
                    .getBy('id', paymentMethod.bank_charge_prod_id);

                console.log("Fallback product => ", bank_charge_prod);

                if (bank_charge_prod) {
                    this.dialog.add(AlertDialog, {
                        title: _t('Error'),
                        body: _t('There is already an electronic payment in progress.'),
                    });
                } else {
                    this.dialog.add(AlertDialog, {
                        title: 'Bank charge Product',
                        body: 'Bank charge product is not available in pos..!!',
                    });
                }
                return false;
            }
        } else {
            super.addNewPaymentLine(paymentMethod);
        }
    }

});


//patch(Order.prototype, {
//
//    get_total_with_tax() {
//        let total = super.get_total_with_tax(...arguments);
//
//        // Example: add 0.60 extra
//        total += 0.60;
//
//        return total;
//    },
//
//});



//   getChange() {
//        let { order_sign, order_remaining: remaining } = this.taxTotals;
//        if (this.config.cash_rounding) {
//            remaining = this.getRoundedRemaining(this.config.rounding_method, remaining);
//        }
//        return -order_sign * remaining;
//    }

//patch(Order.prototype, {
//    getChange() {
//        // Check if any payment line uses a bank charge method
//        const hasBankCharge = this.get_paymentlines().some(line => line.payment_method?.is_bank_charge);
//
//        if (hasBankCharge) {
//            return 0;
//        }
//
//        return super.getChange(...arguments);
//    }
//});