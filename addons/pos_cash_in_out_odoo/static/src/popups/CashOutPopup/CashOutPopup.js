import { usePos } from "@point_of_sale/app/store/pos_hook";
import { Component , useState , useRef } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { useService } from "@web/core/utils/hooks";
import {  AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";

export class CashOutPopup extends Component{
    static template = "pos_cash_in_out_odoo.CashOutPopup"; 
    static components = {Dialog};
    static props = {
        confirm: Function,
        close: Function,
        getPayload: Function,
		diff_threshold_amount: { type: Number,optional:true},
    }

    setup(){
        super.setup(); 
        this.pos = usePos();
        this.state = useState({
            amount: 0,
            reason:"",
        }); 
        this.orm = useService("orm");
        this.error2 = useRef("error2");
        this.dialog = useService("dialog");
    }

    save_summary_details(operation, entered_reason, entered_amount){
		this.props.close(); 
		this.pos.showScreen('CashInOutReceiptScreen',{ 
			operation:operation,
			purpose:entered_reason,
			amount:entered_amount
		});
	}

    isNumber(value){
        return isNaN(value);
    }

    async CashOutClick(){
        const user = this.pos.user;
		const session_id = this.pos.session.id;
		const entered_amount = this.state.amount; 
		if(this.props.diff_threshold_amount){
			if(entered_amount > this.props.diff_threshold_amount){
				this.error2.el.textContent = "Enter Amount should not more than Withdrawal amount.";
				this.error2.el.classList.remove('d-none')
				setTimeout(() =>{
					this.error2.el.classList.add('d-none')
				},2000);
				return;	
			}else if(entered_amount > this.pos.config.cash_withdraw){
				this.error2.el.textContent = "Enter Amount should is more than Withdrawal Limit amount.";
				this.error2.el.classList.remove('d-none')
				setTimeout(() =>{
					this.error2.el.classList.add('d-none')
				},2000);
				return;	
			}else{
				var money_out_diff = this.props.diff_threshold_amount - entered_amount
				var session_value = await this.orm.call(
					'pos.session',
					'get_pos_session_data',
					[1,this.pos.session.id,money_out_diff],
				);
			}
		}

		if(this.state.amount === '' || this.isNumber(this.state.amount))
		{   
			this.error2.el.textContent = "Please enter amount In the Format of Number!";
			this.error2.el.classList.remove('d-none')
			setTimeout(() =>{
                this.error2.el.classList.add('d-none')
            },2000);
			return;
		}
		else if(this.state.reason == '')
		{ 
			this.error2.el.textContent = "Please enter reason.";
			this.error2.el.classList.remove('d-none')
			setTimeout(()=> {
                this.error2.el.classList.add('d-none')
            },2000);
			return;
		}
		else{
			this.orm.call(
				'cash.box.in',
				'create_cash_out',
				[0,user.id, this.state.reason, this.state.amount, session_id],

			).then((output) =>{
				if (output == true){

					this.save_summary_details('Take Money Out', this.state.reason,this.state.amount)
					
				} else {
                    this.dialog.add(AlertDialog, {
                        title: _t('No Cash Register'),
                        body: _t('There is no cash register for this PoS Session'),
                    });
				}
			});
		}
    }
}