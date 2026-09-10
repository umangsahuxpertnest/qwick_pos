/** @odoo-module **/

import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { patch } from "@web/core/utils/patch";
import { PosComponent } from "@point_of_sale/app/components/pos_component";

// Patch ProductScreen with custom function
patch(ProductScreen.prototype, {
    setup() {
        super.setup();
    },

    onClickShowProductList() {
        const products = this.env.pos.db.get_product_by_category(0); // 0 = all
        this.productsToDisplay = products;
        this.render();
    },
});

// Define a new control button component
class ShowProductListButton extends PosComponent {
    onClicklistview() {
        this.env.pos.chrome.activeScreen.onClickShowProductList();
    }
}
ShowProductListButton.template = "ShowProductListButton";

// Register button in ProductScreen
ProductScreen.addControlButton({
    component: ShowProductListButton,
    condition() {
        return true; // always show
    },
});
