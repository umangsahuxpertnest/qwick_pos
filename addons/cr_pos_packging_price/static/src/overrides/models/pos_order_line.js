import { PosOrderline } from "@point_of_sale/app/models/pos_order_line";
import { Orderline } from "@point_of_sale/app/generic_components/orderline/orderline";
import { patch } from "@web/core/utils/patch";

patch(PosOrderline.prototype, {
    setup(vals) {
        return super.setup(...arguments);
    },
    getDisplayData() {
        return {
            ...super.getDisplayData(),
            package: this.cr_package_id?.name || "",
        };
    },
    setUnitPrice(price) {
        if (this.cr_package_id) {
            const parsed = parseFloat(price);
            this.price_unit = isNaN(parsed) ? 0 : parsed;
            this.setDirty();
            return;
        }
        return super.setUnitPrice(...arguments);
    },
    getUnitPrice() {
        if (this.cr_package_id) {
            return this.price_unit || 0;
        }
        return super.getUnitPrice(...arguments);
    },
    can_be_merged_with(orderline) {
        return (
            this.cr_package_id?.id === orderline.cr_package_id?.id &&
            super.can_be_merged_with(...arguments)
        );
    }
});

patch(Orderline, {
    props: {
        ...Orderline.props,
        line: {
            ...Orderline.props.line,
            shape: {
                ...Orderline.props.line.shape,
                package: { type: String, optional: true },
            },
        },
    },
});
