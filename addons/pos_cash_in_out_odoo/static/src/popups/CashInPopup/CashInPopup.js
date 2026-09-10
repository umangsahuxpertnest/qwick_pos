
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { Component , useState , useRef } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { useService } from "@web/core/utils/hooks";
import { ConfirmationDialog, AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";

export class CashInPopup extends Component{
    static template = "pos_cash_in_out_odoo.CashInPopup"; 
    static components = {Dialog};
    static props = {
        confirm: Function,
        close: Function,
        getPayload: Function,
    }

    setup(){
        this.pos = usePos();
        this.orm = useService("orm");
        this.state = useState({
            amount: 0,
            reason:"",
        })
        this.error1 = useRef("error1");
        this.dialog = useService("dialog"); 
    }

    isNumber(value){
        return isNaN(value);
    }

    save_summary_details(operation, entered_reason, entered_amount){
		this.props.close(); 
		this.pos.showScreen('CashInOutReceiptScreen',{ 
			operation:operation,
			purpose:entered_reason,
			amount:entered_amount
		});
	}

    async CashInClick(){
        const user = this.pos.user;
		const session_id = this.pos.session.id;
		if(this.state.amount === '' || this.isNumber(this.state.amount))
		{   
			this.error1.el.textContent = "Please enter amount In the Format of Number!";
			this.error1.el.classList.remove('d-none')
			setTimeout(() =>{
                this.error1.el.classList.add('d-none')
            },2000);
			return;
		}
		else if(this.state.reason == '')
		{ 
			this.error1.el.textContent = "Please enter reason.";
			this.error1.el.classList.remove('d-none')
			setTimeout(()=> {
                this.error1.el.classList.add('d-none')
            },2000);
			return;
		}
		else{
			this.orm.call(
				'cash.box.in',
				'create_cash_in',
				[0,user.id, this.state.reason, this.state.amount, session_id],

			).then((output) =>{
				if (output == true){

					this.save_summary_details('Put Money In', this.state.reason,this.state.amount)
					
				} else {
					this.dialog.add(ConfirmationDialog, {
                        title: _t('Order Created'),
                        body: _t('Order Created')
                       });
                    this.dialog.add(AlertDialog, {
                        title: _t('No Cash Register'),
                        body: _t('There is no cash register for this PoS Session'),
                    });
				}
			});
		}
    }
}
