/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { BarcodeReader } from "@point_of_sale/app/barcode/barcode_reader_service";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";

patch(BarcodeReader.prototype, {
    showNotFoundNotification(code) {
        const barcodeStr = code.code;
        console.log("Barcode not found", barcodeStr);
        this.dialog.add(ConfirmationDialog, {
            title: _t("Product not found"),
            body: _t("Do you want to add a new product for barcode: ") + barcodeStr,
            confirmLabel: _t("Create Product"),
            cancelLabel: _t("Cancel"),
            confirm: () => {
                this.action.doAction("point_of_sale.product_product_action_add_pos", {
                    additionalContext: {
                        default_barcode: barcodeStr,
                    }
                });
            }
        });
    }
});
