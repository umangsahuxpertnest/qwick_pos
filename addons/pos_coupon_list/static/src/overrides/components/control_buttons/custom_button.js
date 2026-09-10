/** @odoo-module **/
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { TextInputPopup } from "@point_of_sale/app/utils/input_popups/text_input_popup";
import { _t } from "@web/core/l10n/translation";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";
import { patch } from "@web/core/utils/patch";

patch(ControlButtons.prototype, {
	// async clickPromoCode() {

	// 	const coupon = this.pos.models["loyalty.card"].getAll().filter((el)=> el.program_id.program_type === 'coupons');
    //     this.dialog.add(TextInputPopup, {
    //         title: _t("Enter Code"),
    //         placeholder: _t("Gift card or Discount code"),
    //         getPayload: async (code) => {
    //             code = code.trim();
    //             if (code !== "") {
    //                 const res = await this.pos.activateCode(code);
    //                 console.log("rseeeeeeee",res)
    //                 if (res !== true) {
    //                     this.notification.add(res, { type: "danger" });
    //                 }
    //             }
    //         },
    //     });
    // },
	
});