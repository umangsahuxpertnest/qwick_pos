// odoo.define('hn_utility.custom_branding_frontend', function(require) {
//     "use strict";

//     var publicWidget = require('web.public.widget');

//     publicWidget.registry.CustomPromotion = publicWidget.Widget.extend({
//         selector: '.o_brand_promotion',
//         start: function () {
//             this.$el.html("<p>New Custom Promotion</p>");
//         },
//     });
// });

// hn_utility/static/src/js/patch_control_buttons.js
import { patch } from "@web/core/utils/patch";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";

patch(ProductScreen.prototype, {
    setup() {
        // this._super();
        super.setup();
        console.log("DOM LOADING")
        setTimeout(() => {
            const buttons = document.querySelectorAll('.control-buttons button');
            const buttonInfo = [...buttons].map(btn => ({
                text: btn.innerText.trim(),
                classList: [...btn.classList],
                title: btn.getAttribute('title') || '',
            }));
            console.log("🧪 Control Buttons:", buttonInfo);
        }, 1500); // wait for DOM to be ready
    }
});
