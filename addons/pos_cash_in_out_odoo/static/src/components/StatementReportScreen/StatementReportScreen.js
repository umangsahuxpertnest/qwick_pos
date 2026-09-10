import { ReceiptScreen } from "@point_of_sale/app/screens/receipt_screen/receipt_screen";
import { useRef } from "@odoo/owl"; 
import { useService } from "@web/core/utils/hooks";
import { isMobileOS } from "@web/core/browser/feature_detection";
import { registry } from "@web/core/registry";
import { StatementSummaryReceipt } from "../StatementSummaryReceipt/StatementSummaryReceipt";

export class StatementReportScreen extends ReceiptScreen{
    static template = "pos_cash_in_out_odoo.StatementReportScreen";
    static props = {
        ...ReceiptScreen.props, 
        statement_data: Array, 
        stmt_st_date: String, 
        stmt_end_date: String,
    }; 
    static components = { StatementSummaryReceipt };

    setup(){
        super.setup(); 
        this.BiPrintButton = useRef("bi_print_statement_button");
        this.printer = useService("printer");
        this.mobile = isMobileOS();
    }

    back(){
        if(!this.mobile) {
            this.pos.showScreen("ProductScreen");
        }
    }

    async printReceipt(){
        this.BiPrintButton.el.className = "fa fa-fw fa-spin fa-circle-o-notch";
        const isPrinted = await this.printer.print(StatementSummaryReceipt,   {
            statement_data:this.props.statement_data,
            stmt_st_date : this.props.stmt_st_date,
            stmt_end_date : this.props.stmt_end_date,
            
        },
        { webPrintFallback: true }); 

        if(isPrinted) this.BiPrintButton.el.className = "fa fa-print";
    }
}

registry.category("pos_screens").add("StatementReportScreen",StatementReportScreen);
