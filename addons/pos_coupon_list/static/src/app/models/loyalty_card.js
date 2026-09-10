
import { registry } from "@web/core/registry";
import { LoyaltyCard } from "@pos_loyalty/overrides/models/loyalty_card";
import { patch } from "@web/core/utils/patch";

patch(LoyaltyCard.prototype,{
    get searchString() {

        const fields = [
            "code",
            "program_id",
            
        ];
        return fields
            .map((field) => {
               
                return this[field] || "";
            })
            .filter(Boolean)
            .join(" ");
    },

    exactMatch(searchWord) {
        const fields = ["program_id"];
        return fields.some((field) => this[field] && this[field] === searchWord);
    }
})
