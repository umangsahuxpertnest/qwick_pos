/** @odoo-module */

import { patch } from "@web/core/utils/patch";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { SelectionPopup } from "@point_of_sale/app/utils/input_popups/selection_popup";
import {
    makeAwaitable,
} from "@point_of_sale/app/store/make_awaitable_dialog";
import { _t } from "@web/core/l10n/translation";

patch(ProductScreen.prototype, {
    async _barcodeProductAction(code) {

        let isCustomBarcodePattern = false
        let customBarcode = code.code;

        const rules = this.pos.models['barcode.rule'];
        const nomenclatures = this.pos.models['barcode.nomenclature'].filter((rec) => rec.display_name === "Default Nomenclature");
        // const barcodes = this.pos.models['res.config.settings'];
        if (nomenclatures.length > 0) {
            nomenclatures[0].rule_ids.map((rule) => {
                if(rule.display_name == "QWIK Barcodes") {
                    customBarcode = this.applyPattern(code.code , rule.pattern)
                    isCustomBarcodePattern = true

                    // console.log(rule.display_name)
                    // console.log(rule.type)
                    // console.log(rule.sequence)
                    // console.log(rule.pattern)
                    // console.log("PATTERN ",this.applyPattern(code.code , rule.pattern))


                    // console.log("PATTERN ",this.applyPattern('12345678901234', 'F(1),L(2)'))
                    // console.log("PATTERN ",this.applyPattern(code.code , 'F(1),L(2)'))
                    // console.log("PATTERN ",this.applyPattern(code.code, 'F(2)'))
                    // console.log("PATTERN ",this.applyPattern(code.code, 'L(3)'))
                }

            })
        }



        // const barcode_rec = this.pos.models['product.barcode'].filter((rec) => rec.barcode === code.base_code)
        // const barcode_rec = this.pos.models['product.barcode'].filter((rec) => rec.barcode === code.code)
        const barcode_rec = this.pos.models['product.barcode'].filter((rec) => rec.barcode === customBarcode)


        let barcode;
        if (barcode_rec.length > 0) {
            if (barcode_rec.length === 1) {
                barcode = barcode_rec[0]
            } else {
                const selectionList = barcode_rec.map((rec) => ({
                    id: rec.id,
                    label: `${rec.product_id.display_name} ${rec.packaging_id ? '- Package :' + rec.packaging_id.name : '- Default'} `,
                    item: rec,
                }));
                const payload = await makeAwaitable(this.dialog, SelectionPopup, {
                    title: _t("Select the product"),
                    list: selectionList,
                });
                if (payload) {
                    barcode = payload
                }
            }
        }
        if (barcode) {
            if (barcode.product_id) {
                const vals = { product_id: barcode.product_id }
                if (barcode.packaging_id) {
                    const pkg = barcode.packaging_id
                    vals.price_unit = pkg.list_price / pkg.qty
                    vals.qty = pkg.qty
                    vals.cr_package_id = pkg
                }
                await this.pos.addLineToCurrentOrder(
                    vals,
                    { code, merge: false },
                    barcode.product_id.needToConfigure()
                );
                this.numberBuffer.reset();
            }
        } else {
            await super._barcodeProductAction(code);
        }

    },
    applyPattern(barcode, pattern) {
        if (!barcode || !pattern) return barcode;

        const regexF = /F\((\d+)\)/;
        const regexL = /L\((\d+)\)/;

        let skipFront = 0;
        let removeLast = 0;

        const fMatch = pattern.match(regexF);
        const lMatch = pattern.match(regexL);

        if (fMatch) {
            skipFront = parseInt(fMatch[1], 10);
        }
        if (lMatch) {
            removeLast = parseInt(lMatch[1], 10);
        }

        let result = barcode;

        if (skipFront > 0) {
            result = result.substring(skipFront);
        }

        if (removeLast > 0) {
            result = result.slice(0, -removeLast);
        }

        return result;
    }

});

