/** @odoo-module **/

// QwikPOS - contextual numeric keypad.
//
// The numpad used to occupy ~230px at the bottom of the left pane at all
// times, which is why only four or five order lines were ever visible. It is
// now collapsed by default and expands on numeric intent, so the cart keeps
// that height for the work the cashier actually does most: scanning and
// reading back the current sale.
//
// Nothing is removed. The three mode keys (Qty / % / Price) are always on
// screen in the cart toolbar - tapping one both selects the mode, exactly as
// the numpad key did, and opens the digit grid. A labelled toggle next to them
// opens and closes it manually. Keyboard entry, the barcode reader and the
// Qty/Discount/Price shortcuts from bi_pos_keyboard_shortcut_access all keep
// working while collapsed, because they go through the number buffer and the
// order line, not through the grid.

import { patch } from "@web/core/utils/patch";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { browser } from "@web/core/browser/browser";
import { useState, useEffect } from "@odoo/owl";

const STORAGE_KEY = "qwikpos.keypad_open";
const MODE_VALUES = ["quantity", "discount", "price"];

patch(ProductScreen.prototype, {
    setup() {
        super.setup(...arguments);

        // Collapsed unless this till's cashier chose otherwise; the choice
        // survives a refresh so a counter that prefers the pad open keeps it.
        this.qpKeypad = useState({ open: qpReadStoredState() });

        // Scanning and searching are the two moments the cashier needs the
        // cart, not the pad. Fold it away as soon as either starts.
        useEffect(
            (searchWord, scanning) => {
                if (searchWord || scanning) {
                    this.qpKeypad.open = false;
                }
            },
            () => [this.pos.searchProductWord, this.pos.scanning]
        );
    },

    /**
     * The Qty / % / Price keys, taken straight from the numpad definition so
     * their labels, translations and disabled state (no manual discount, no
     * price-control rights) stay in one place.
     */
    get qpModeButtons() {
        return this.getNumpadButtons().filter((button) => MODE_VALUES.includes(button.value));
    },

    /**
     * Selecting a mode is numeric intent: set the mode through the core
     * handler (which captures and resets the buffer) and reveal the digits.
     */
    qpSelectMode(value) {
        this.onNumpadClick(value);
        this.qpSetKeypad(true);
    },

    qpToggleKeypad() {
        this.qpSetKeypad(!this.qpKeypad.open);
    },

    qpSetKeypad(open) {
        this.qpKeypad.open = open;
        try {
            browser.localStorage.setItem(STORAGE_KEY, open ? "1" : "0");
        } catch {
            // Private browsing or a full quota - the preference is a nicety,
            // never a reason to break the screen.
        }
    },
});

function qpReadStoredState() {
    try {
        return browser.localStorage.getItem(STORAGE_KEY) === "1";
    } catch {
        return false;
    }
}
