import { _t } from "@web/core/l10n/translation";
import { NumberPopup } from "@point_of_sale/app/utils/input_popups/number_popup";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { patch } from "@web/core/utils/patch";
import { AgeConfirmPopup } from "@sdpl_customer_age_calculate/js/popup";
import { Dialog } from "@web/core/dialog/dialog";

patch(ControlButtons.prototype, {
    async display_cal_age() {
        const onConfirm = (isAdult) => {
            if (isAdult) {
                this.pos.notification.add(_t(`Custom Age is Valid`), {
                    type: "success",
                    sticky: false,
                });

            }
            else {
//                console.log("Invalid age.");
                this.pos.notification.add(_t(`Custom Age is Invalid`), {
                    type: "danger",
                    sticky: false,
                });

            }
        }
        const popup = await this.env.services.dialog.add(AgeConfirmPopup, {
            inputString: "Your DL data here",
            title: "Age Verification",
            onConfirm,
        })
    },

    async display_at_case() {
        const order = this.pos.selectedOrder;
        const selectedLine = order?.get_selected_orderline();

        if (!selectedLine) {
            this.pos.notification.add(_t("No order line selected"), {
                type: "warning",
                sticky: false,
            });
            return;
        }
        const product = selectedLine.product_id;
        if (product.packaging_ids && product.packaging_ids.length > 0 ) {
            const case_packaging_ids = product.packaging_ids.filter(packaging => packaging.cr_is_case);
            if (case_packaging_ids.length > 0) {
                const pkg = case_packaging_ids[0];
                selectedLine.price_type = "manual";
                selectedLine.set_unit_price(pkg.list_price / pkg.qty);
                return;
            }
        }
        this.pos.notification.add(_t("No case packaging found"), {
            type: "warning",
            sticky: false,
        });
    }

});
