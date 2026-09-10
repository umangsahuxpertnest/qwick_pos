import { Component } from "@odoo/owl"; 
import { usePos } from "@point_of_sale/app/store/pos_hook";

export class StatementSummaryReceipt extends Component{
    static template = "pos_cash_in_out_odoo.StatementSummaryReceipt"; 
	static props = {
		statement_data: Array, 
        stmt_st_date: String, 
        stmt_end_date: String,
	}
    setup(){
        super.setup(); 
        this.pos = usePos();
    }
    get user_statements(){
		let env_st = this.props.statement_data[2];
		let user_statements = [];
		for(const statement_data of env_st){
			user_statements.push(statement_data);
		}
		return user_statements;
	}
}