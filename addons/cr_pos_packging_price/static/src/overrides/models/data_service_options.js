import { DataServiceOptions } from "@point_of_sale/app/models/data_service_options";
import { patch } from "@web/core/utils/patch";

patch(DataServiceOptions.prototype, {
    get databaseTable() {
        return {
            ...super.databaseTable,
            "cr.removed.orderline.item": {
                key: "id",
                condition: (record) => {
                    return (
                        !record.product_id && record.employee_id
                    );
                },
            },

        };
    },
});
