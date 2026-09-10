/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { DropdownItem } from "@web/core/dropdown/dropdown_item";
import { isIosApp } from "@web/core/browser/feature_detection";

patch(DropdownItem.prototype, {
    _isMobileDevice() {
        const isMobile = /Mobi|Android|iPhone|iPad|iPod|Windows Phone/i.test(navigator.userAgent);
        const isSmallScreen = window.innerWidth <= 1024;

        return isMobile || isSmallScreen || isIosApp();
    },

    setup() {
        super.setup();

        if (this._isMobileDevice()) {
            this._moveReorderButton();
        }
    },

    _moveReorderButton() {
    setTimeout(() => {

            const reorderButtons = document.querySelectorAll('.o-dropdown-item.dropdown-item.o-navigable.o-dropdown-item-unstyled-button button');
            const container = document.querySelector('.o_control_panel_breadcrumbs.d-flex.align-items-center.gap-1.order-0.h-lg-100');
            console.log(reorderButtons)
            console.log(container)
            if (container) {
                reorderButtons.forEach((button) => {
                    const span = button.querySelector('span');
                    const existingButton = container.querySelector('.moved-to-navbar');
                    if (span && span.textContent.trim() === "Reorder" && !button.classList.contains('moved-to-navbar') && !existingButton) {
                        button.style.display = "none";
                        button.classList.add('moved-to-navbar');

                        const wrapperButton = document.createElement('button');
                        wrapperButton.innerHTML = button.innerHTML;
                        wrapperButton.className = button.className;
                        wrapperButton.addEventListener('click', () => {
                            button.dispatchEvent(new Event('click', { bubbles: true }));

                            const actionService = this.env.services.action;
                            actionService.doAction(383);
                        });

                        container.appendChild(wrapperButton);
                    }
                });
            }}, 5);

    },
});