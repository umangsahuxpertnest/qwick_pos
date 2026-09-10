/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { ProductDialog } from "../../../js/product_dialog";
import { ProductUnreservedDialog } from "../../../js/product_unreserved_dialog";
import { _t } from "@web/core/l10n/translation";

patch(ControlButtons.prototype, {
    async onclick_product_reserve_button() {

        try {
            // Fetch product list dynamically using RPC
            const posConfig = this.pos.config; // Access the POS configuration
            const pickingTypeId = posConfig.picking_type_id;
            const allProducts = this.pos.models['product.product'].readAll();

// Filter for only stockable products (goods)
const productList = allProducts.filter(product => product.type === "consu");

            const customerList = this.pos.models['res.partner'].readAll()

            const location_id = await this.env.services.orm.call('product.product','get_picking_location',[pickingTypeId.id])
            // Show ProductDialog with the fetched product list
            this.dialog.add(ProductDialog, {
                title: _t("Reserve Products"),
                body: _t("Select a product and enter a reserve quantity."),
                productList: productList,
                customerList: customerList,
                location_id :location_id,
                confirm: (data) => {
                    console.log("Confirmed Action:", data);
                    this.pos.notification.add(_t(`Product is successfully reversed!!`), {
                    type: "success",
                    sticky: false,
                });
                    // Implement logic to handle the reserved product and quantity
                },
                close: () => {
                    console.log("Dialog Closed");
                },
               
            });
        } catch (error) {
            console.error("Error fetching products:", error);
        }
    
    },


    async onclick_product_unreserved_button(){
    try{
    const customer = await this.env.services.orm.call(
            'pos.reserver.product.details', // Model name
            'search_read', // Method to fetch data
            [
                [], // No specific domain to fetch all records
                ['partner_id', 'partner_name'], // Fields to retrieve
            ]
        );
 const customerList = customer.map(cust => {
    return {
        id: Array.isArray(cust.partner_id) ? cust.partner_id[0] : cust.partner_id, // Use partner_id[0] as the id
        partner_id: Array.isArray(cust.partner_id) ? cust.partner_id : [cust.partner_id, cust.partner_name],
        partner_name: cust.partner_name
    };
})
// Remove duplicates based on 'id'
.filter((value, index, self) =>
    index === self.findIndex((t) => (
        t.id === value.id // Check if 'id' is unique
    ))
);

     const reservedDetails = await this.env.services.orm.call(
            "pos.reserver.product.details",
            "search_read_user_timezone",
            []);

    this.dialog.add(ProductUnreservedDialog,{
    title: _t("Unreserved Products"),
    pos_product_reserved_details: reservedDetails,
    customerList : customerList,
    confirm: (updatedEntries) => {
                console.log("Updated Entries after unreserve:", updatedEntries);
                this.pos.notification.add(_t(`Product is successfully Unreserved!!`), {
                    type: "success",
                    sticky: false,
                });
            },
            close: () => {
                console.log("Dialog closed.");
            },

    })
    } catch (error){
    console.error("Error fetching products:",error);}
    }
});
