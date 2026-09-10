import { ReceiptScreen } from "@point_of_sale/app/screens/receipt_screen/receipt_screen";
import { CashInOutReceipt } from "@pos_cash_in_out_odoo/components/CashInOutReceipt/CashInOutReceipt";
import { registry } from "@web/core/registry";
import { isMobileOS } from "@web/core/browser/feature_detection";
import { useRef } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

export class CashInOutReceiptScreen extends ReceiptScreen{
    static template = "pos_cash_in_out_odoo.CashInOutReceiptScreen";
    static props = {
        ...ReceiptScreen.props,
        operation: String, 
        purpose: String, 
        amount: String,
    }
    static components = { CashInOutReceipt };

    setup(){
        super.setup();
        this.mobile = isMobileOS();
        this.biDownload = useRef("bi-order-print-receipt-button"); 
        this.printer = useService("printer");
    }
    back(){ 
        if (!this.isMobile) {
            this.pos.showScreen("ProductScreen");
        }
    }

    async printReceipt() {
        this.biDownload.el.className = "fa fa-fw fa-spin fa-circle-o-notch";
        const isPrinted = await this.printer.print(
            CashInOutReceipt,
            {
                operation:this.props.operation,
                amount : this.props.amount,
                purpose : this.props.purpose,
                
            },
            { webPrintFallback: true }
        );

        if (isPrinted) {
            this.currentOrder._printed = true;
        }

        if (this.biDownload.el) {
            this.biDownload.el.className = "fa fa-print";
        }
    }
}

registry.category("pos_screens").add("CashInOutReceiptScreen",CashInOutReceiptScreen);