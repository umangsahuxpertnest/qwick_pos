/** @odoo-module **/
import { _t } from "@web/core/l10n/translation";
import { Component, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { TextInputPopup } from "@point_of_sale/app/utils/input_popups/text_input_popup";
import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";
import { Input } from "@point_of_sale/app/generic_components/inputs/input/input";
import { unaccent } from "@web/core/utils/strings";
import { fuzzyLookup } from "@web/core/utils/search";

patch(TextInputPopup, {
    components: {
        ...TextInputPopup.components,
        Input,
    },
    
});

patch(TextInputPopup.prototype, {
    setup() {
        super.setup(...arguments);
        this.pos = usePos();
        this.ui = useState(useService("ui"));
        this.state = useState({
            query: null,
            previousQuery: "",
            currentOffset: 0,
        });
    },
    getCoupons() {
        const searchWord = unaccent((this.state.query || "").trim(), false);
        const coupons = this.pos.models["loyalty.card"].getAll().filter((el) => (el.program_id.program_type === 'coupons') && (el.points_display !== '0 Coupon points' && el.points_display !== undefined));
        var coupon_list = coupons
        
        console.log("coupon_list",coupon_list)
        const exactMatches = coupon_list.filter((coupon) => coupon.exactMatch(searchWord));       
        if (exactMatches.length > 0) {
            return exactMatches;
        }

        const availableCoupons = searchWord
            ? fuzzyLookup(searchWord, coupon_list, (coupon) => unaccent(coupon.searchString, false))
            : coupon_list
                  .slice(0, 1000)
                  .toSorted((a, b) =>
                      this.props.coupon?.id === a.id
                          ? -1
                          : this.props.coupon?.id === b.id
                          ? 1
                          : (a.name || "").localeCompare(b.name || "")
                  );

        return availableCoupons;
    },
    applyCoupon(couponCode) {
        const textarea = document.querySelector("textarea[placeholder='Gift card or Discount code']");
        if (textarea) {
            textarea.value = couponCode;
            textarea.dispatchEvent(new Event('input')); // Trigger change event to update bound data
        }
    },
});