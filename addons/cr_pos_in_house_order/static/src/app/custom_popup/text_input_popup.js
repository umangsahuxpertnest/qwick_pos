import { Component, onMounted, useRef, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";

export class TextInputPopup extends Component {
    static template = "cr_pos_in_house_order.TextInputPopup";
    static components = { Dialog };
    static props = {
        title: String,
        buttons: { type: Array, optional: true },
        getPayload: Function,
        close: Function,
    };
    static defaultProps = {
        buttons: [],
    };

    setup() {
        this.state = useState({
            in_house_comment: "",
        });
        this.inputRefs = {
            in_house_comment: useRef("in_house_comment"),
        };

        // Using setTimeout to wait for the rendering cycle to complete
        onMounted(() => {
            setTimeout(() => {
                if (this.inputRefs.in_house_comment.el) {
                    this.inputRefs.in_house_comment.el.focus();
                }
            }, 0); // Focus after a single event loop cycle
        });
    }

    confirm() {
        const { in_house_comment } = this.state;
        const inputs = { in_house_comment };
        this.props.getPayload(inputs);
        this.props.close();
    }

    close() {
        this.props.close();
    }
}




