import { patch } from "@web/core/utils/patch";
import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { PosOrderLineRefund } from "@point_of_sale/app/models/pos_order_line_refund";

// `TicketScreen.getToRefundDetail` stores a `PosOrderLineRefund` in
// `order.uiState.lineToRefund`, and that object holds a live reference to the
// whole models registry. `PosData.syncDataWithIndexedDB` runs
// `JSON.stringify(order.serializeState())` on every order, so a single refund
// detail makes the whole IndexedDB sync throw "Converting circular structure to
// JSON" -- after which nothing is cached locally any more.
//
// Keep only the plain fields on the way out, and rebuild real
// `PosOrderLineRefund` instances on the way back in so the `line` /
// `destination_order` / `maxQty` getters keep working.
const refundDetailFields = ["uuid", "line_uuid", "destination_order_uuid", "qty"];

patch(PosOrder.prototype, {
    setupState(vals) {
        super.setupState(...arguments);

        const lineToRefund = {};
        for (const [uuid, detail] of Object.entries(vals?.lineToRefund || {})) {
            lineToRefund[uuid] =
                detail instanceof PosOrderLineRefund
                    ? detail
                    : new PosOrderLineRefund(detail, this.models);
        }
        this.uiState.lineToRefund = lineToRefund;
    },

    serializeState() {
        const state = super.serializeState(...arguments);

        state.lineToRefund = Object.fromEntries(
            Object.entries(this.uiState.lineToRefund || {}).map(([uuid, detail]) => [
                uuid,
                Object.fromEntries(refundDetailFields.map((f) => [f, detail[f]])),
            ])
        );

        return state;
    },
});
