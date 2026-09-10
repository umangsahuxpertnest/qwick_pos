import { patch } from "@web/core/utils/patch";
import { PosStore } from "@point_of_sale/app/store/pos_store";
import { browser } from "@web/core/browser/browser";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { rpc } from "@web/core/network/rpc";



patch(PosStore.prototype, {

    
});

// Extend the ProductScreen with the new button functionality
//registry.category("screens").extend("ProductScreen", AtCaseButton);
