import { registry } from "@web/core/registry";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { Component, useState } from "@odoo/owl";
// import { Orderline } from "@point_of_sale/app/generic_components/orderline/orderline";
// import { OrderWidget } from "@point_of_sale/app/generic_components/order_widget/order_widget";
import { SplitBillScreen } from "@pos_restaurant/app/split_bill_screen/split_bill_screen";
import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { PosOrderline } from "@point_of_sale/app/models/pos_order_line";
import { PosPayment } from "@point_of_sale/app/models/pos_payment";
import { patch } from "@web/core/utils/patch";
// import { Product } from "@point_of_sale/app/store/models";
import { PosStore } from "@point_of_sale/app/store/pos_store";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";


// patch(ProductScreen.prototype, {

//     async addProductToOrder(product){
//         super.addProductToOrder(product)
//         // var order = this.pos.get_order()
        
//         // var list_1 = []
//         this.pos.get_order().get_orderlines().forEach((line) => {
//             console.log("PRODUCT LINE ",line)
//                if(line.product_id.is_ebt) {
//                     // vals.tax_ids = []
//                     // line.tax_ids = []
//                     // line.tax_ids = []
//                     line.price_subtotal_incl = product.price_subtotal
//                     line.product_id.taxes_id = [];
//                     // line.update({ tax_ids: [], price_subtotal_incl: line.price_subtotal })
//                     console.log("PRODUCT LINE ",line)
//                 }
//         })

//         // var order = this.pos.get_order()
//         // const lines = order.get_orderlines();

//         // for (const line of lines) {
//         //     if(line.product_id.is_ebt) {
//         //         // vals.tax_ids = []
//         //         // line.tax_ids = []
//         //         product.tax_ids = []
//         //         product.price_subtotal_incl = product.price_subtotal
//         //         line.update({ tax_ids: [], price_subtotal_incl: line.price_subtotal })
//         //     }
//         //     console.log("PRODUCT LINE ",line)
//         // }

        
//     }
// })

patch(PosStore.prototype, {

    // async addLineToCurrentOrder(vals, opt = {}, configure = true) {
        
    //     vals.taxes_id = []
    //     super.addLineToCurrentOrder(vals, opt, configure);
        
    //     const order = this.get_order();
    //     const lines = order.get_orderlines();

    //     // console.log("LINE ",lines)
    //     for (const line of lines) {
    //         if(line.product_id.is_ebt) {
                
    //             line.tax_ids = []
    //             // this.tax_ids = []
                
    //             // line.taxes_id = []
                
    //             line.product_id.taxes_id = [];
    //             line.order_id.amount_total = (line.order_id.amount_tax - line.product_id.lst_price)
    //             line.update({ tax_ids: [] })
    //         }
    //         // console.log("O LINE ",line,vals)
    //     }
        
    //     // vals.price_unit = vals.product_id.set_taxes([])
    //     // vals.qty = payload.qty
    //     // opt.merge = false;
    //     // vals.cr_package_id = payload
        
    // },


});

patch(SplitBillScreen.prototype, {
    setup() {
        super.setup();
        // this.pos = usePos();
        // this.qtyTracker = useState({});
        // this.priceTracker = useState({});
        // setTimeout(() => {
        // },500)
        this.setDefaultOrder()
    },
    async postSplitOrder(originalOrder, newOrder) {
        for (const line of newOrder.lines) {
            console.log("LINES AFTER POST ",line)
            if(line.product_id.is_ebt) {
                
                line.tax_ids = []
                
                // line.product_id.taxes_id = [];
                // line.order_id.amount_total = (line.order_id.amount_tax - line.product_id.lst_price)
                // line.update({ tax_ids: [] })
            }
        }
    },
    setDefaultOrder() {
        // const MainLines = this.currentOrder.get_orderlines();
        const lines = this.currentOrder.get_orderlines();

        // for (const MailLine of MainLines) {
        //     const lines = MailLine.getAllLinesInCombo();

            for (const line of lines) {

                if(line.product_id.is_ebt) {
                // if(line.product_id.is_ebt) {

                    // if (!line.is_pos_groupable()) {
                    //     if (this.qtyTracker[line.uuid] === line.get_quantity()) {
                    //         this.qtyTracker[line.uuid] = 0;
                    //     } else {
                    //         this.qtyTracker[line.uuid] = line.get_quantity();
                    //     }
                    // } else
                    if (!this.qtyTracker[line.uuid]) {
                        this.qtyTracker[line.uuid] = line.qty;
                    } else if (this.qtyTracker[line.uuid] === line.get_quantity()) {
                        this.qtyTracker[line.uuid] = line.qty;
                    } else {
                        this.qtyTracker[line.uuid] += line.qty;
                    }

                    // this.priceTracker[line.uuid] = (line.get_price_with_tax() / line.qty) * this.qtyTracker[line.uuid];
                    this.priceTracker[line.uuid] = (line.get_unit_price() * line.qty);
                }

            // }
        }
    },

})