/** @odoo-module */

import { patch } from "@web/core/utils/patch";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { SelectionPopup } from "@point_of_sale/app/utils/input_popups/selection_popup";
import {
    makeAwaitable,
} from "@point_of_sale/app/store/make_awaitable_dialog";
import { _t } from "@web/core/l10n/translation";
import { unaccent } from "@web/core/utils/strings";
import { fuzzyLookup } from "@web/core/utils/search";


patch(ProductScreen.prototype, {
    getProductsBySearchWord(searchWord) {
        const res = super.getProductsBySearchWord(searchWord)
        // debugger
        const partners = this.searchVendorPartners(searchWord)
        const availableProducts = []
        if (partners.length) {
            for (const product of this.products) {
                if (product.cr_vendor_ids.some(vendor_id => partners.some(partner => partner.id === vendor_id.id))) {
                    availableProducts.push(product)
                }
            }
        }
        if (availableProducts.length) {
            // this.isSearchActive = true;
            return Array.from(new Set([...availableProducts, ...res]));
        }
        return res
    },
    get partnerSearchString() {
        const fields = [
            "name",
            "parent_name",
        ];
        return fields
            .map((field) => {
                if ((field === "phone" || field === "mobile") && this[field]) {
                    return this[field].split(" ").join("");
                }
                return this[field] || "";
            })
            .filter(Boolean)
            .join(" ");
    },
    searchVendorPartners(searchWord) {
        var searchWord = unaccent((searchWord || "").trim(), false);
        const partners = this.pos.models["res.partner"].getAll();

        const availablePartners = searchWord
            ? fuzzyLookup(searchWord, partners, (partner) => unaccent(partner.searchString, false))
            : partners
                .slice(0, 1000)
                .toSorted((a, b) =>
                    this.props.partner?.id === a.id
                        ? -1
                        : (a.name || "").localeCompare(b.name || "")
                );

        return availablePartners;
    }
});

