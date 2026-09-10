import { patch } from "@web/core/utils/patch";
import { TicketScreen } from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import {
    BACKSPACE,
    DECIMAL,
    ZERO,
    getButtons,
} from "@point_of_sale/app/generic_components/numpad/numpad";

// The order the quick-filter chips are laid out in. Paid comes first because
// that is now the default view. Any key a sibling module adds to
// `_getFilterOptions()` and that is not listed here is appended after these, so
// the bar keeps offering every state that actually exists (for instance
// bi_pos_closed_session_reports adds BIRECEIPT) without this module having to
// know about it.
const FILTER_ORDER = ["SYNCED", "ACTIVE_ORDERS", "ONGOING", "PAYMENT", "RECEIPT"];

patch(TicketScreen.prototype, {
    setup() {
        super.setup(...arguments);

        // Cashiers open the Orders screen to look up a *finished* sale -
        // reprint a receipt, refund a line, check a total. The carts that are
        // still open are already one tap away on the navbar order tabs, so
        // "All active orders" was almost never the list they wanted.
        //
        // Only the default is changed: a caller that asks for a specific
        // filter through `stateOverride` (the Refund control button, the
        // Reprint Receipt button) still gets exactly what it asked for.
        if (!this.props.stateOverride?.filter) {
            this.state.filter = "SYNCED";
            // The in-progress cart is not part of the paid list, so leaving it
            // selected would fill the detail pane with an order that matches no
            // visible row.
            this.state.selectedOrderUuid = null;
        }
    },

    /**
     * The same options the search bar's dropdown used to offer, flattened into
     * a one-tap chip bar. `getSearchBarConfig` below hides the dropdown, so
     * these chips are the only filter control and the two can never disagree
     * about which filter is active.
     *
     * @returns {Array<{ key: string, text: string, indented: boolean }>}
     */
    getQuickFilters() {
        const options = this._getFilterOptions();
        const keys = [
            ...FILTER_ORDER.filter((key) => options.has(key)),
            ...[...options.keys()].filter((key) => !FILTER_ORDER.includes(key)),
        ];
        return keys.map((key) => ({
            key,
            text: options.get(key).text,
            indented: Boolean(options.get(key).indented),
        }));
    },

    isQuickFilterActive(key) {
        // Core treats a null filter as "all active orders".
        return this.state.filter ? this.state.filter === key : key === "ACTIVE_ORDERS";
    },

    /**
     * Only "All active orders" gets a count: it is the one number a cashier
     * acts on (how many carts are parked). The paid list is server-paginated,
     * so its length here would only ever say "30".
     */
    getQuickFilterCount(key) {
        if (key !== "ACTIVE_ORDERS") {
            return 0;
        }
        return this.pos.models["pos.order"].filter(this.activeOrderFilter).length;
    },

    getSearchBarConfig() {
        const config = super.getSearchBarConfig(...arguments);
        // The chip bar replaces the dropdown; showing both would mean two
        // controls for one piece of state, and the dropdown keeps its own copy
        // of the selection so it would fall out of step the moment a chip is
        // tapped.
        return { ...config, filter: { ...config.filter, show: false } };
    },

    /**
     * The raw state key behind `getStatus()`, so the template can colour the
     * status pill without having to match a translated label.
     */
    getStatusKey(order) {
        if (
            order.uiState?.locked &&
            (order.get_screen_data().name === "" || this.state.filter === "SYNCED")
        ) {
            return "SYNCED";
        }
        return this._getScreenToStatusMap()[order.get_screen_data().name] || "UNKNOWN";
    },

    isRefundOrder(order) {
        return order.get_total_with_tax() < 0;
    },

    /**
     * Core reuses the product screen's 4x4 pad here, but on this screen the
     * whole right-hand column is dead weight: `% Disc` and `Price` are handed
     * to <Numpad> already disabled, `+/-` too, and `Qty` is the only mode there
     * is, so tapping it changes nothing. Four of the sixteen keys do anything
     * beyond the digits.
     *
     * Dropping them leaves a plain 3-column keypad - the template derives its
     * column count from `buttons.length / 4`, so twelve buttons lay themselves
     * out as 3x4 with no markup change. A quarter narrower and, with the
     * stylesheet's key height, appreciably shorter, which is height the order
     * lines above get back: the pane has to hold a ten-line ticket without the
     * pad pushing the list down to three visible rows.
     */
    getNumpadButtons() {
        return getButtons([DECIMAL, ZERO, BACKSPACE]);
    },
});
