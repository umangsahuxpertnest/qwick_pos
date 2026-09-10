import { PosStore } from "@point_of_sale/app/store/pos_store";
import { registry } from "@web/core/registry";

patch(PosStore.prototype, {
    async _processData(loadedData) {
        await super._processData(loadedData);
        this.db.customizations = loadedData['pos.ui.customization'] || [];
    }
});