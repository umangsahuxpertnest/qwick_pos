import { PosOrderline } from "@point_of_sale/app/models/pos_order_line";
import { Orderline } from "@point_of_sale/app/generic_components/orderline/orderline";
import { OrderWidget } from "@point_of_sale/app/generic_components/order_widget/order_widget";
import { patch } from "@web/core/utils/patch";
import { formatCurrency } from "@point_of_sale/app/models/utils/currency";


patch(PosOrderline.prototype, {
    setup() {
        super.setup(...arguments);
        this._card_percent = this.config.card_percentage ?? 0;
        this._without_tax_price = this.config.without_tax_price;
        // const payment_method = this.order_id.payment_method_id

    },

    getDisplayData() {
        //    this.get_all_prices().priceWithTax;
        const base = super.getDisplayData();
        const priceWithTax = this.get_price_with_tax();
        const priceWithOutTax = this.get_price_without_tax();
        console.log("THIS ORDERLINE UPDATED ", this.order_id?.payment_ids[0]?.payment_method_id?.name)
        // const payment_line = this.pos.get_order().get_paymentline_by_uuid(uuid);

        let totalprice = 0;   // ✅ Declare once    
        let final_price = 0;   // ✅ Declare once

        if (this.config.without_tax_price) {
            if (this._card_percent > 0) {
                totalprice = priceWithTax + (this._card_percent * (priceWithOutTax / 100));
                final_price = this.get_unit_price();
            } else {
                totalprice = priceWithOutTax;
                final_price = this.get_unit_price();

            }
        } else {
            if (this._card_percent > 0) {
                totalprice = priceWithTax + (this._card_percent * (priceWithOutTax / 100));


            } else {
                totalprice = priceWithTax;

            }
        }

        return {
            ...base,
            card_price: totalprice,
            priceWithOutTax: priceWithOutTax,
            priceWithTax: priceWithTax,
            final_price: final_price,
            payment_method_id: this.order_id?.payment_ids[0]?.payment_method_id?.name || "Other"
        };
    },
});

patch(Orderline, {
    props: {
        ...Orderline.props,
        line: {
            ...Orderline.props.line,
            shape: {
                ...Orderline.props.line.shape,

                card_price: { type: Number, optional: true },

                priceWithOutTax: { type: Number, optional: true },
                priceWithTax: { type: Number, optional: true },
                _card_percent: { type: Number, optional: true },
                final_price: { type: Number, optional: true },
                payment_method_id: { type: String, optional: true },



            },
        },
    },
});

patch(OrderWidget.prototype, {
    get card_total_raw() {
        const cardPercentage = this.env.services.pos.config.card_percentage || 0;
        const lines = this.props.lines || [];

        if (cardPercentage <= 0) return 0;

        let total = 0;
        for (const line of lines) {
            const lineTotal = line.get_price_without_tax();
            const lineTotalWithTax = line.get_price_with_tax();
            const taxPrice = lineTotalWithTax - lineTotal;
            const lineWithSurcharge = taxPrice + lineTotal + (cardPercentage * lineTotal / 100);
            total += this.env.utils.roundCurrency(lineWithSurcharge);
        }

        return this.env.utils.roundCurrency(total);
    },

    get card_total() {
        return this.env.utils.formatCurrency(this.card_total_raw);
    },
});