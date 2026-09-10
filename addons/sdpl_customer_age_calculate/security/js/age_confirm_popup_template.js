/** @odoo-module **/

import { AbstractAwaitablePopup } from "@point_of_sale/components/abstract_awaitable_popup";
import { registry } from "@web/core/registry";

export class SuccessfulVerifyPopup extends AbstractAwaitablePopup {
    clickCancel() {
        this.trigger("close-popup");
    }
}

SuccessfulVerifyPopup.template = "SuccessfulVerifyPopup";

// Register the popup component
registry.category("popups").add("SuccessfulVerifyPopup", SuccessfulVerifyPopup);
