
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { patch } from "@web/core/utils/patch";
import { CashInPopup } from "@pos_cash_in_out_odoo/popups/CashInPopup/CashInPopup";
import { CashOutPopup } from "@pos_cash_in_out_odoo/popups/CashOutPopup/CashOutPopup";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";
import { CashInOutStatementPopup } from "../popups/CashInOutStatementPopup/CashInOutStatementPopup";
import { _t } from "@web/core/l10n/translation";

patch(ControlButtons.prototype,{
    setup(){
        super.setup();
    },
    async openCashInPopUp(){
        const CasInPopUp = await makeAwaitable(this.dialog,CashInPopup,{confirm: ()=>{}}); 
    }, 
    async openCashOutPopUp(){ 
        const cashOutPopup = await makeAwaitable(this.dialog,CashOutPopup,{confirm: ()=>{}}); 
    },
    async openPrintStatementPopup(){
        const statementPopup = await makeAwaitable(this.dialog,CashInOutStatementPopup,{confirm: ()=>{}}); 
    }
})