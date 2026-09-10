import { Component } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";
export class CashInOutReceipt extends Component {
    static template = "pos_cash_in_out_odoo.CashInOutReceipt";

    static props = {
        operation: {type:String,optional: false},
        amount: {type:String,optional: false},
        purpose: {type:String,optional: false},
    }

    setup(){
        this.pos = usePos();
    }
}