import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";
import { Dialog } from "@web/core/dialog/dialog";
import { Component , useState , useRef , onWillStart } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";

export class CashInOutStatementPopup extends Component{
    static template = "pos_cash_in_out_odoo.CashInOutStatementPopup"; 
    static components = {Dialog};
    static props = {
        confirm: Function,
        close: Function,
        getPayload: Function,
    };

    setup(){
        super.setup();
        this.pos = usePos();
        this.orm = useService("orm");
        this.state = useState({
            start_date:'', 
            end_date:"", 
        })
        this.warning = useRef("warning");
    }

    setUser(ev){
        this.state.selected_user = ev.currentTarget.value;
    }
    async PrintStatement(){
        if(!this.state.start_date || !this.state.end_date){
            this.warning.el.textContent = "Please select start date and End Date";
            this.warning.el.classList.remove('d-none');
            setTimeout(()=> {
                this.warning.el.classList.add('d-none');
            },2000);
            return;
        } 
        const selected_user = document.querySelector("#bi_cashier"); 

        await this.orm.call("pos.cash.in.out",'get_statement_data',
            [1, this.state.start_date, this.state.end_date,selected_user.value])
            .then((output)=>{
                this.pos.showScreen("StatementReportScreen",{
                    statement_data:output,
					stmt_st_date:this.state.start_date,
					stmt_end_date:this.state.end_date,
                });
                this.props.close(); 
            })
    }

    get users(){
        const users = []
        this.pos.users.map((item)=>{
            users.push(item._raw)
        }); 
        return users;
    }
}