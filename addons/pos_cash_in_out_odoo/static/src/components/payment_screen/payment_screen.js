import { patch } from "@web/core/utils/patch";
import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import { useService } from "@web/core/utils/hooks";
import { CashOutAlertPopup } from "@pos_cash_in_out_odoo/popups/CashOutAlertPopup/CashOutAlertPopup";
import { _t } from "@web/core/l10n/translation";

patch(PaymentScreen.prototype, {
    setup() {
        super.setup();
        this.orm = useService("orm");
    },
    async validateOrder(isForceValidate) {
         super.validateOrder(...arguments);
        if (this.pos.config.set_maximum_difference) {
            const session_data = await this.orm.searchRead(
                    "pos.session",
                    [["id", "=", this.pos.session.id]],
                    ["name", 'order_ids', 'pos_cash_threshold_value']
                );
                if (this.currentOrder) {
                if (session_data[0]) {
                    if (session_data[0].order_ids.length === 1) {
                        var diff_threshold_amount = 0;

                        var total_paid = this.currentOrder.get_total_paid()
                        var config_threshold = this.pos.config.cash_threshold

                        diff_threshold_amount = total_paid - config_threshold

                        if (total_paid > config_threshold && config_threshold > 0) {
                             await this.dialog.add(CashOutAlertPopup, {
                                title: _t('Cash Drawer Alert'),
                                total_paid: this.env.utils.formatCurrency(total_paid),
                                config_threshold: this.env.utils.formatCurrency(config_threshold),
                                diff_threshold_amount: diff_threshold_amount,
                                confirm:()=>{}
                            })
                        }
                    } else {
                        var diff_threshold_amount = 0;

                        var config_threshold = this.pos.config.cash_threshold
                        if (this.currentOrder.get_total_paid() > config_threshold && config_threshold > 0) {
                            var total_paid = this.currentOrder.get_total_paid() + config_threshold + session_data[0].pos_cash_threshold_value
                            diff_threshold_amount = total_paid - config_threshold

                            await this.dialog.add(CashOutAlertPopup, {
                                title: _t('Cash Drawer Alert'),
                                total_paid: this.env.utils.formatCurrency(total_paid),
                                config_threshold: this.env.utils.formatCurrency(config_threshold),
                                diff_threshold_amount: diff_threshold_amount,
                                confirm:()=>{}, 
                            })
                        }
                    }
                }

            }
        }
    }, 
})