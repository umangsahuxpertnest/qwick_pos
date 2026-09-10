/** @odoo-module */

import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { AlertDialog, ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { Component, onMounted, useState, reactive, onWillRender } from "@odoo/owl";


patch(PaymentScreen.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
        this.dialog = useService("dialog");
    },
    async click_back(){
        let self = this;
        let orderlines = this.currentOrder.get_orderlines()
        if(orderlines){
            const result = orderlines.filter(isBankCharge);
            function isBankCharge(line) {
                return line.is_bankCharge == true;
            }
            if(result.length > 0){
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
            }else{
                this.pos.showScreen("ProductScreen");
            }
        }
    },


    addNewPaymentLine(paymentMethod) {
    // original function: click_paymentmethods
    if (paymentMethod.is_bank_charge){

        console.log("Payment Method => ", paymentMethod);
//        console.log("bank_charge_prod_id => ", paymentMethod.raw.bank_charge_prod_id);

        let result = this.currentOrder.add_paymentline(paymentMethod);
        console.log("1111111111=============== => ", result);

        if (result){

            let orderlines = this.pos.get_order().get_orderlines();

            let bank_charge_prod = this.env.services.pos.data.models['product.product']
                .getBy('id', paymentMethod.raw.bank_charge_prod_id);

            console.log("Bank charge product record => ", bank_charge_prod);

            if(orderlines){
                const bankLines = orderlines.filter(line => line.is_bankCharge === true);
                console.log("Existing bank charge lines => ", bankLines);
            }

            if (paymentMethod.charges_type == "percentage"){   // fixed typo
                let bank_charge_amount = result.get_amount();

                bank_charge_amount = ((paymentMethod.charges_amount * bank_charge_amount)/100);

                let a = (Math.ceil(bank_charge_amount * 100) / 100).toFixed(2);

                console.log("Calculated bank charge => ", a);

                this.selectedPaymentLine.set_curamount(parseFloat(a));

                let new_amount = parseFloat(a) + this.selectedPaymentLine.get_amount();

                console.log("Final amount with charge => ", new_amount);

                this.selectedPaymentLine.set_amount(new_amount);
            }

            this.numberBuffer.reset();
            return true;
        }
        else{
            console.log("Fallback bank_charge_prod_id => ", paymentMethod.raw.bank_charge_prod_id);

            let bank_charge_prod = this.env.services.pos.data.models['product.product']
                .getBy('id', paymentMethod.bank_charge_prod_id);

            console.log("Fallback product => ", bank_charge_prod);

            if(bank_charge_prod){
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


