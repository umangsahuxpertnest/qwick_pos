/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { useDebounced } from "@web/core/utils/timing";
import { _t } from "@web/core/l10n/translation";
import { deserializeDateTime, formatDate } from "@web/core/l10n/dates";
import { formatCurrency } from "@web/core/currency";

// The "how receiving works" strip is a teaching aid, not a permanent fixture:
// once the store knows the flow it should be able to put it away. Per browser,
// because it is about the person reading the screen, not about the company.
const FLOW_KEY = "purchase_receipts.flow_hidden";

/** SQL datetime string -> a short local date, or an em dash. */
function asDate(value) {
    return value ? formatDate(deserializeDateTime(value)) : "—";
}

export class PurchaseReceipts extends Component {
    static template = "purchase_receipts.Page";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");

        this.state = useState({
            screen: "home",
            loading: true,
            error: null,
            config: null,
            overview: null,
            orders: null,
            ordersLoading: false,
            includeFull: false,
            orderQuery: "",
            receiptQuery: "",
            // Order whose transfers are listed out, for the rare order that
            // was split across more than one of them.
            expanded: null,
            flowHidden: browser.localStorage.getItem(FLOW_KEY) === "1",
        });

        this.searchOrders = useDebounced(() => this.loadOrders(), 250);
        this.searchReceipts = useDebounced(() => this.loadOverview(), 250);

        onWillStart(async () => {
            try {
                this.state.config = await this.orm.call(
                    "purchase.receipts",
                    "get_receiving_config",
                    []
                );
                await this.loadOverview();
            } catch (error) {
                this.state.error = this.errorMessage(error);
            } finally {
                this.state.loading = false;
            }
        });
    }

    errorMessage(error) {
        return error.data?.message || error.message || _t("Could not load this page.");
    }

    // -- data --------------------------------------------------------------

    async loadOverview() {
        try {
            this.state.overview = await this.orm.call(
                "purchase.receipts",
                "get_receiving_overview",
                [],
                { query: this.state.receiptQuery }
            );
            this.state.error = null;
        } catch (error) {
            // A page that fails should say so in its own frame rather than
            // throw the user into the generic error dialog with no way back.
            this.state.error = this.errorMessage(error);
        }
    }

    async loadOrders() {
        this.state.ordersLoading = true;
        try {
            const result = await this.orm.call(
                "purchase.receipts",
                "get_purchase_orders",
                [],
                { query: this.state.orderQuery, include_full: this.state.includeFull }
            );
            this.state.orders = result.orders;
            this.state.error = null;
        } catch (error) {
            this.state.error = this.errorMessage(error);
            this.state.orders = [];
        } finally {
            this.state.ordersLoading = false;
        }
    }

    async refresh() {
        if (this.state.screen === "orders") {
            await this.loadOrders();
        } else {
            await this.loadOverview();
        }
    }

    // -- screens -----------------------------------------------------------

    async openOrderPicker() {
        this.state.screen = "orders";
        this.state.expanded = null;
        if (this.state.orders === null) {
            await this.loadOrders();
        }
    }

    async backHome() {
        this.state.screen = "home";
        await this.loadOverview();
    }

    onOrderQuery(ev) {
        this.state.orderQuery = ev.target.value;
        this.searchOrders();
    }

    onReceiptQuery(ev) {
        this.state.receiptQuery = ev.target.value;
        this.searchReceipts();
    }

    async toggleIncludeFull() {
        this.state.includeFull = !this.state.includeFull;
        await this.loadOrders();
    }

    dismissFlow() {
        this.state.flowHidden = true;
        browser.localStorage.setItem(FLOW_KEY, "1");
    }

    showFlow() {
        this.state.flowHidden = false;
        browser.localStorage.removeItem(FLOW_KEY);
    }

    // -- order rows --------------------------------------------------------

    /**
     * How one order presents itself.
     *
     * `none` is an order every one of whose transfers was cancelled. It gets a
     * warning and no Receive button on purpose: the fix is to look at the
     * order, not to invent a receipt that would not be linked to it.
     */
    statusMeta(status) {
        switch (status) {
            case "pending":
                return { label: _t("Not Received"), tone: "blue", cta: _t("Receive") };
            case "partial":
                return { label: _t("Partially Received"), tone: "amber", cta: _t("Receive remaining") };
            case "full":
                return { label: _t("Fully Received"), tone: "green", cta: _t("View receipt") };
            default:
                return { label: _t("No open receipt"), tone: "red", cta: null };
        }
    }

    /**
     * Receive against one order.
     *
     * One open transfer is the overwhelmingly common case and opens straight
     * away. More than one means the delivery was split (several warehouses, or
     * a receipt somebody split by hand), and then the row expands so the user
     * says which one arrived rather than the page guessing.
     */
    receive(order) {
        if (order.open.length === 1) {
            this.openReceipt(order.open[0].id);
        } else if (order.open.length > 1) {
            this.state.expanded = this.state.expanded === order.id ? null : order.id;
        } else if (order.done_count) {
            // Fully received: show what was received rather than nothing.
            this.openOrder(order.id);
        }
    }

    isExpanded(order) {
        return this.state.expanded === order.id;
    }

    // -- navigation --------------------------------------------------------

    /**
     * Open an existing incoming transfer.
     *
     * `receipt_master` is used when the database has it and the standard form
     * otherwise. The tag comes from the server rather than from an import, so
     * this module never has to depend on a module that is not installed
     * everywhere.
     */
    openReceipt(pickingId) {
        const tag = this.state.config.receipt_page_tag;
        if (tag) {
            this.action.doAction({
                type: "ir.actions.client",
                tag,
                name: _t("Receipt"),
                params: {},
                context: {
                    active_id: pickingId,
                    active_ids: [pickingId],
                    active_model: "stock.picking",
                },
            });
            return;
        }
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "stock.picking",
            res_id: pickingId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    /**
     * Start a receipt with no purchase order behind it.
     *
     * `restricted_picking_type_code` is what `stock.picking._default_picking_type_id`
     * reads; it is on the standard Receipts action for the same reason. Without
     * it a new transfer opens with no operation type, and since the source and
     * destination locations and the shipping policy are all computed from it,
     * Save comes back with four "Invalid fields" at once.
     */
    newReceipt() {
        const context = { restricted_picking_type_code: "incoming" };
        const tag = this.state.config.receipt_page_tag;
        if (tag) {
            this.action.doAction({
                type: "ir.actions.client",
                tag,
                name: _t("New Receipt"),
                params: {},
                context: { ...context, receipt_master_new: true },
            });
            return;
        }
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "stock.picking",
            views: [[false, "form"]],
            target: "current",
            context,
        });
    }

    openOrder(orderId) {
        const tag = this.state.config.order_page_tag;
        if (tag) {
            this.action.doAction({
                type: "ir.actions.client",
                tag,
                name: _t("Purchase Order"),
                params: {},
                context: {
                    active_id: orderId,
                    active_ids: [orderId],
                    active_model: "purchase.order",
                },
            });
            return;
        }
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "purchase.order",
            res_id: orderId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    // -- formatting --------------------------------------------------------

    money(value, currencyId) {
        return formatCurrency(value || 0, currencyId || this.state.config.company_currency_id);
    }

    day(value) {
        return asDate(value);
    }
}

registry.category("actions").add("purchase_receipts.receiving", PurchaseReceipts);
