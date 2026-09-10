// static/src/js/custom_button.js
// import { PosComponent } from "@point_of_sale/app/components/pos_component";
import { patch } from "@web/core/utils/patch";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { Component,useRef, useState, xml } from "@odoo/owl";

export class RenameUIButton extends Component {
    setup() {
        super.setup();
        this.pos = usePos();
    }

    onClick() {
        this.showPopup('RenameButtonsPopup');
    }
}
RenameUIButton.template = 'RenameUIButton';

patch(ControlButtons.prototype, {
    controlButtons() {
        return {
            ...this._super(),
            rename_ui: {
                component: RenameUIButton,
                position: ['after', 'discount'],
            },
        };
    }
});
