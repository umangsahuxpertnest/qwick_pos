/** @odoo-module */

import { patch } from "@web/core/utils/patch";
import { PosStore } from "@point_of_sale/app/store/pos_store";

patch(PosStore.prototype, {


    async processServerData() {
        await super.processServerData();
        this._loadProductBarcode(this.models['product.barcode'].getAll())
        
    },

  _loadProductBarcode(barcodes){
        var self=this;
        self.barcode_by_name={};
        barcodes.forEach(function (barcode){
            self.barcode_by_name[barcode.barcode] = barcode;
        });
    }
    
});