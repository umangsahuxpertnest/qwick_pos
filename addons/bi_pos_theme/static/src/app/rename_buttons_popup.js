// static/src/js/rename_buttons_popup.js
// import { PosComponent } from "@point_of_sale/app/components/pos_component";
import { usePos } from "@point_of_sale/app/store/pos_hook";
// import { useState } from "@odoo/owl";
// import { useRef } from "@odoo/owl";
import { Component,useRef, useState, xml } from "@odoo/owl";

export class RenameButtonsPopup extends Component {
    setup() {
        this.pos = usePos();
        this.state = useState({
            buttons: this.getButtonList()
        });
    }

    getButtonList() {
        const existing = JSON.parse(localStorage.getItem("pos_button_renames") || '{}');
        const btns = [...document.querySelectorAll('.control-buttons button')];
        return btns.map((btn, index) => ({
            original: btn.innerText.trim(),
            updated: existing[btn.innerText.trim()] || btn.innerText.trim(),
            className: btn.className,
            index,
        }));
    }

    updateLabel(index, value) {
        this.state.buttons[index].updated = value;
    }

    applyChanges() {
        const mapping = {};
        this.state.buttons.forEach(item => {
            mapping[item.original] = item.updated;
        });
        localStorage.setItem("pos_button_renames", JSON.stringify(mapping));
        this.applyRenames(mapping);
        this.env.services.popup.close();
    }

    applyRenames(mapping) {
        const btns = document.querySelectorAll('.control-buttons button');
        btns.forEach(btn => {
            const current = btn.innerText.trim();
            if (mapping[current]) {
                btn.innerText = mapping[current];
            }
        });
    }
}
RenameButtonsPopup.template = 'RenameButtonsPopup';
