import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";

patch(PosStore.prototype, {

    async processServerData() {
        await super.processServerData();
        let self = this;
        self.pos_shortcut_screen = this.models["pos.shortcut.screen"].getAll();
        self.pos_payment_method_shortcut_screen = this.models["pos.payment.method.shortcut.screen"].getAll();
        self.pos_shortcut_value = this.models["shortcut.value"].getAll();
    },   
});