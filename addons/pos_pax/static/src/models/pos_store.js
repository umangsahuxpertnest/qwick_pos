import { patch } from "@web/core/utils/patch";
import { PosStore } from "@point_of_sale/app/store/pos_store";
import { formatDate, formatDateTime, serializeDateTime } from "@web/core/l10n/dates";
import { parseUTCString, qrCodeSrc, random5Chars, uuidv4 } from "@point_of_sale/utils";

patch(PosStore.prototype, {
    getReceiptHeaderData(order) {
        const result = super.getReceiptHeaderData(...arguments);
        if (order) {
            // formmat date and time saprately
            result.date = formatDateTime(parseUTCString(order.date_order), { format: "MM/dd/yyyy" });
            result.time = formatDateTime(parseUTCString(order.date_order), { format: "HH:mm:ss" });
            result.item_count = order.lines?.reduce((items, line) => items + line.qty, 0) ?? 0;
            result.parseJson = JSON.parse;
            result.parseInfo =(arr) => {
                let obj = {};
                arr.forEach((element) => {
                    let key = element.split('=')[0];
                    let value = element.split('=')[1];
                    obj[key] = value;
                });
                return obj;
            }
    
        }
        return result;
    }
});
