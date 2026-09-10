/** @odoo-module */

/**
 * Cart quantity stepper (+ / -) and remove-line (x) handlers.
 *
 * They live on OrderSummary and take the clicked `line` as an argument,
 * because OrderSummary is the only place that holds the real pos.order.line
 * record. The Orderline component itself only ever receives
 * `line.getDisplayData()` - a plain display object with no link back to the
 * record - so the buttons are rendered from order_summary.xml and passed into
 * Orderline through slots (see product_screen.xml).
 *
 * The previous version patched Orderline and acted on
 * `order.get_selected_orderline()`. That needed two clicks: the first click
 * only bubbled up to OrderSummary.clickLine() and selected the line, and the
 * second one finally found a selected line to act on. Worse, while line B was
 * selected, a click on line A's + / - / x changed or deleted B. Every handler
 * here works on the clicked line and every button stops propagation, so
 * selection is never toggled and never consulted.
 */

import { patch } from "@web/core/utils/patch";
import { OrderSummary } from "@point_of_sale/app/screens/product_screen/order_summary/order_summary";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";

patch(OrderSummary.prototype, {
    /** A combo child is priced through its parent, so step the parent. */
    steppedLine(line) {
        return line.combo_parent_id || line;
    },

    /** Refund lines carry a negative quantity - those stay on the numpad. */
    canStepQty(line) {
        return !this.steppedLine(line).refunded_orderline_id;
    },

    canDecreaseQty(line) {
        return this.canStepQty(line) && this.steppedLine(line).get_quantity() > 1;
    },

    async changeLineQty(line, delta) {
        const order = this.pos.get_order();
        if (!order || !line || !this.canStepQty(line)) {
            return;
        }
        const target = this.steppedLine(line);
        const newQty = target.get_quantity() + delta;
        // The x removes a line; the stepper never empties one by accident.
        if (newQty < 1) {
            return;
        }
        this.numberBuffer.reset();

        // Configs that restrict quantity changes (restaurant mode, tip lines)
        // have their own flow - go through the core handler instead of
        // bypassing it. Not reachable on a plain shop config.
        if (this.pos.disallowLineQuantityChange() || target.isTipLine()) {
            this.pos.numpadMode = "quantity";
            this.pos.selectOrderLine(order, target);
            await this.updateSelectedOrderline({ buffer: String(newQty), key: null });
            return;
        }

        const result = target.set_quantity(newQty, Boolean(target.combo_line_ids?.length));
        if (result !== true) {
            this.dialog.add(AlertDialog, result);
            return;
        }
        for (const child of target.combo_line_ids || []) {
            child.set_quantity(newQty, true);
        }
    },

    removeLine(line) {
        const order = this.pos.get_order();
        if (!order || !line) {
            return;
        }
        this.numberBuffer.reset();
        // removeOrderline() drops the whole combo and re-selects a valid line.
        order.removeOrderline(this.steppedLine(line));
    },
});
