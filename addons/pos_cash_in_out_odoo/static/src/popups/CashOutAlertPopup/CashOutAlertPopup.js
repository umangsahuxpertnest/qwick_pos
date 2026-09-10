import { Component  } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { Dialog } from "@web/core/dialog/dialog";
import { useService } from "@web/core/utils/hooks";
import { CashOutPopup } from "@pos_cash_in_out_odoo/popups/CashOutPopup/CashOutPopup";

export class CashOutAlertPopup extends Component{
    static template = "pos_cash_in_out_odoo.CashOutAlertPopup";
    static components = {Dialog};
    static defaultProps = {
        total_paid: '',
        title: _t('Alert'),
    };

    static props = {
        confirm: Function,
        close: Function,
        config_threshold: String,
        total_paid:{ type: String,optional:true}, 
        diff_threshold_amount: { type: Number,optional:true},
        title: { type: String,optional:true},
    }

    setup() {
        super.setup();
        this.dialog = useService("dialog");
        this.title = this.props.title ;
    }

    async CashInClick(){
       await this.dialog.add(CashOutPopup,{confirm:()=>{},getPayload:()=>{},diff_threshold_amount:this.props.diff_threshold_amount}); 
       this.props.close();
    }
}