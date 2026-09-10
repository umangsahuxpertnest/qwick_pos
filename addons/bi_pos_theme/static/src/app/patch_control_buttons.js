// import { patch } from "@web/core/utils/patch";
// import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";

// patch(ProductScreen.prototype, {
//     setup() {
//         // this._super();
//         super.setup();
//         console.log("DOM LOADING")
//         setTimeout(() => {
//             const buttons = document.querySelectorAll('.control-buttons button');
//             const buttonInfo = [...buttons].map(btn => ({
//                 text: btn.innerText.trim(),
//                 classList: [...btn.classList],
//                 title: btn.getAttribute('title') || '',
//             }));
//             console.log("🧪 Control Buttons:", buttonInfo);
//         }, 1500); // wait for DOM to be ready
//     }
// });
import { patch } from "@web/core/utils/patch";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { usePos } from "@point_of_sale/app/store/pos_hook";

patch(ProductScreen.prototype, {
    mounted() {
        this._super();

        setTimeout(() => {
            const { pos } = usePos();
            const customizations = pos.db.customizations || [];

            customizations.forEach(cfg => {
                if (cfg.target === 'button') {
                    const buttons = [...document.querySelectorAll('.control-buttons button')];
                    buttons.forEach(btn => {
                        if (btn.innerText.trim() === cfg.identifier) {
                            btn.innerText = cfg.new_label;
                        }
                    });
                }
                // Add similar logic for popups using title or content
            });
        }, 1500);
    }
});
