/** @odoo-module */

import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";

patch(PosStore.prototype,{
    async processServerData() {
        await super.processServerData()
        this.users = this.data.models["users"].getAll();
    },
})

