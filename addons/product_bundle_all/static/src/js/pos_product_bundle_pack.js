/** @odoo-module */

import { PosOrderline } from "@point_of_sale/app/models/pos_order_line"; 
import { patch } from "@web/core/utils/patch";
import { Orderline } from "@point_of_sale/app/generic_components/orderline/orderline";
 


patch(PosOrderline.prototype, {

    setup() {
        super.setup(...arguments); 
        const product_model = this.models['product.product'].getAll();
        const pack_model = this.models['product.pack'].getAll();  
        this.product_pack = product_model.filter(product => product.is_pack === true); 
        this.pos_product_pack = pack_model; 
        this.get_product_bundle_pack =  this.get_product_bundle_pack || {};
    },
    //@override
    clone() {
        const orderline = super.clone(...arguments);
        orderline.get_product_bundle_pack = this.get_product_bundle_pack_data();
        return orderline;
    },
    //@override
    getDisplayData() {  
        return {
            ...super.getDisplayData(),
            get_product_bundle_pack: this.get_product_bundle_pack_data(),
        };
    },
    //@override
    export_for_printing() {
        const json = super.export_for_printing(...arguments); 
        json.get_product_bundle_pack = this.get_product_bundle_pack_data();
        return json;
    },

    get_product_bundle_pack_data() {   
        var product = this.get_product();   
        var product_pack = this.product_pack; 
        var pos_product_packs = this.pos_product_pack; 
        
        for (var i = 0; i < product_pack.length; i++) {
            if (product_pack[i].id == product.id && product_pack[i].pack_ids.length > 0) {
                var pos_product_bundle_pack = [];
                for (var j = 0; j < product_pack[i].pack_ids.length; j++) {
                    for (var k = 0; k < pos_product_packs.length; k++) {
                        if (pos_product_packs[k].id == product_pack[i].pack_ids[j].id) { 
                            var product_items = {
                                'id': pos_product_packs[k].raw.product_id,
                                'display_name': pos_product_packs[k].name,
                                'uom_id': pos_product_packs[k].uom_id.name,
                                'price': pos_product_packs[k].price, 
                                'qty_uom': pos_product_packs[k].qty_uom * this.qty,
                            };  
                            pos_product_bundle_pack.push(product_items);
                        }
                    }
                }
                return pos_product_bundle_pack;
            }
        } 
    }
});

patch(Orderline, {
    props: {
        ...Orderline.props,
        line: {
            ...Orderline.props.line,
            shape: {
                ...Orderline.props.line.shape,
                get_product_bundle_pack: { type: Array, optional: true },
            },
        },
    },
});


