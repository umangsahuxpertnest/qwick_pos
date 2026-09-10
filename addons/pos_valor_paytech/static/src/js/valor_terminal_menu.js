/** @odoo-module **/

/**
 * "Valor Terminal" menu for the POS Product screen.
 *
 * Surfaces the FULL Valor feature set (every TRAN_MODE/TRAN_CODE the device
 * supports, plus batch/housekeeping ops) behind a single control button —
 * independent of the per-payment-line sale flow in valor_payment.js.
 *
 * Flow:
 *   ControlButtons "Valor Terminal" button -> clickValorTerminal()
 *     -> resolve the POS's terminal(s) via /pos_valor/menu/terminals
 *     -> open ValorTerminalMenu dialog (grouped action buttons)
 *   Selecting an action:
 *     - prompts for amount / TRAN_NO when the op needs them
 *     - POSTs /pos_valor/menu/run
 *       * card-present ops -> poll /pos_valor/menu/poll until final state
 *       * housekeeping ops -> immediate result
 *     - shows an inline result panel with a "Back to menu" button
 */
import { Component, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";
import { rpc } from "@web/core/network/rpc";
import { _t } from "@web/core/l10n/translation";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";
import { NumberPopup } from "@point_of_sale/app/utils/input_popups/number_popup";
import { TextInputPopup } from "@point_of_sale/app/utils/input_popups/text_input_popup";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";

// Each item: { op, label, icon, amount?, tranno?, amountTitle? }
// op must match a key in the controller's _MENU_CARD_OPS / _MENU_IMMEDIATE_OPS.
const MENU_GROUPS = [
    {
        title: _t("Sale"),
        items: [
            { op: "credit_sale", label: _t("Credit Sale"), icon: "fa-credit-card", amount: true },
            { op: "debit_sale", label: _t("Debit Sale"), icon: "fa-credit-card", amount: true },
            { op: "gift_sale", label: _t("Gift Sale"), icon: "fa-gift", amount: true },
            { op: "ebt_food_sale", label: _t("EBT Food Sale"), icon: "fa-cutlery", amount: true },
            { op: "ebt_cash_sale", label: _t("EBT Cash Sale"), icon: "fa-money", amount: true },
            { op: "cash_sale", label: _t("Cash Sale"), icon: "fa-money", amount: true },
        ],
    },
    {
        title: _t("Refund / Void"),
        items: [
            { op: "credit_refund", label: _t("Credit Refund"), icon: "fa-undo", amount: true },
            { op: "debit_refund", label: _t("Debit Refund"), icon: "fa-undo", amount: true },
            { op: "ebt_food_refund", label: _t("EBT Food Refund"), icon: "fa-undo", amount: true },
            { op: "cash_refund", label: _t("Cash Refund"), icon: "fa-undo", amount: true },
            { op: "void", label: _t("Void Transaction"), icon: "fa-ban", tranno: true },
        ],
    },
    {
        title: _t("Authorization"),
        items: [
            { op: "preauth", label: _t("Pre-Auth"), icon: "fa-lock", amount: true },
            { op: "ticket", label: _t("Ticket / Completion"), icon: "fa-check", amount: true, tranno: true },
            {
                op: "tip_adjust", label: _t("Tip Adjustment"), icon: "fa-money",
                amount: true, tranno: true, amountTitle: _t("Enter tip amount"),
            },
        ],
    },
    {
        title: _t("EBT"),
        items: [
            { op: "ebt_food_balance", label: _t("EBT Food Balance"), icon: "fa-search" },
            { op: "ebt_cash_balance", label: _t("EBT Cash Balance"), icon: "fa-search" },
            { op: "ebt_withdrawal", label: _t("EBT Cash Withdrawal"), icon: "fa-money", amount: true },
        ],
    },
    {
        title: _t("Gift Card"),
        items: [
            { op: "gift_activation", label: _t("Activate"), icon: "fa-gift", amount: true },
            { op: "gift_deactivation", label: _t("Deactivate"), icon: "fa-gift" },
            { op: "gift_add_value", label: _t("Add Value"), icon: "fa-plus", amount: true },
            { op: "gift_balance", label: _t("Balance"), icon: "fa-search" },
        ],
    },
    {
        title: _t("Terminal / Batch"),
        items: [
            { op: "device_status", label: _t("Device Status"), icon: "fa-heartbeat" },
            { op: "settlement", label: _t("Settle Batch"), icon: "fa-archive" },
            { op: "reprint", label: _t("Reprint Receipt"), icon: "fa-print" },
            { op: "report_open", label: _t("Open Report"), icon: "fa-file-text-o" },
            { op: "report_close", label: _t("Close Report"), icon: "fa-file-text-o" },
            { op: "report_detail", label: _t("Detail Report"), icon: "fa-file-text-o" },
            { op: "report_tip", label: _t("Tip Report"), icon: "fa-file-text-o" },
            { op: "param_download", label: _t("Param Download"), icon: "fa-download" },
            { op: "app_download", label: _t("App Download"), icon: "fa-download" },
        ],
    },
];

// Poll states that are final (stop polling and show the result).
const FINAL_STATES = [
    "approved", "partial", "declined", "cancelled",
    "error", "timeout", "voided", "refunded",
];

export class ValorTerminalMenu extends Component {
    static template = "pos_valor_paytech.ValorTerminalMenu";
    static components = { Dialog };
    static props = {
        terminals: Array,
        close: Function,
    };

    setup() {
        this.dialog = useService("dialog");
        this.state = useState({
            terminalId: this.props.terminals[0] ? this.props.terminals[0].id : null,
            busy: false,
            statusText: "",
            result: null, // { ok, title, lines: [] }
        });
        this._pollHandle = null;
        this._reqTxnId = null;
    }

    get groups() {
        return MENU_GROUPS;
    }

    clearResult() {
        this.state.result = null;
    }

    _setResult(ok, title, lines) {
        this.state.result = { ok, title, lines: lines.filter((l) => l) };
    }

    _money(cents) {
        const n = parseInt(cents || "0", 10) / 100;
        return isNaN(n) ? String(cents) : n.toFixed(2);
    }

    async runOp(item) {
        if (this.state.busy) {
            return;
        }
        let amount = null;
        let tranNo = null;

        if (item.amount) {
            const res = await makeAwaitable(this.dialog, NumberPopup, {
                title: item.amountTitle || _t("Enter amount"),
                startingValue: "",
            });
            if (res === undefined || res === null || res === "") {
                return; // cancelled
            }
            amount = parseFloat(res);
            if (isNaN(amount)) {
                return;
            }
        }
        if (item.tranno) {
            const res = await makeAwaitable(this.dialog, TextInputPopup, {
                title: _t("Terminal Transaction No (TRAN_NO)"),
                placeholder: _t("e.g. 1234"),
            });
            if (!res) {
                return; // cancelled
            }
            tranNo = String(res).trim();
        }

        this.state.busy = true;
        this.state.result = null;
        this.state.statusText = _t("Sending to terminal…");
        try {
            const resp = await rpc("/pos_valor/menu/run", {
                terminal_id: this.state.terminalId,
                op: item.op,
                amount: amount,
                tran_no: tranNo,
            });
            if (!resp.success) {
                this._setResult(false, item.label, [resp.error || _t("Failed")]);
                return;
            }
            if (resp.polls) {
                this._reqTxnId = resp.req_txn_id;
                await this._poll(item);
            } else {
                this._setResult(resp.approved, item.label, [resp.message || ""]);
            }
        } catch (err) {
            console.error("Valor menu op failed", err);
            this._setResult(false, item.label, [err.message || String(err)]);
        } finally {
            this.state.busy = false;
            this.state.statusText = "";
            this._reqTxnId = null;
        }
    }

    _poll(item) {
        return new Promise((resolve) => {
            const startedAt = Date.now();
            const timeoutMs = 180000; // terminal can take 90–180s to respond
            const interval = 2500;

            const tick = async () => {
                if (Date.now() - startedAt > timeoutMs) {
                    this._stopPolling();
                    this._setResult(false, item.label, [
                        _t("Timed out waiting for the terminal."),
                    ]);
                    resolve();
                    return;
                }
                try {
                    const r = await rpc("/pos_valor/menu/poll", {
                        terminal_id: this.state.terminalId,
                        req_txn_id: this._reqTxnId,
                    });
                    if (r.success && FINAL_STATES.includes(r.state)) {
                        this._stopPolling();
                        this._renderTxnResult(item, r.state, r.response || {});
                        resolve();
                    }
                    // otherwise keep polling (sent/waiting/draft/unknown)
                } catch (err) {
                    console.error("Valor menu poll failed", err);
                }
            };

            this._pollHandle = setInterval(tick, interval);
            this.state.statusText = _t("Waiting for the terminal…");
            tick();
        });
    }

    _renderTxnResult(item, state, resp) {
        const ok = ["approved", "partial", "voided", "refunded"].includes(state);
        const lines = [];
        const desc = resp.desc || resp.msg || "";
        lines.push(_t("Status: %s", state.toUpperCase()) + (desc ? ` — ${desc}` : ""));
        const card = `${resp.card_brand || ""} ${resp.pan || ""}`.trim();
        if (card) {
            lines.push(card);
        }
        if (resp.approval_code) {
            lines.push(_t("Approval: %s", resp.approval_code));
        }
        if (resp.txnid) {
            lines.push(_t("Txn No: %s", resp.txnid));
        }
        if (resp.rrn) {
            lines.push(_t("RRN: %s", resp.rrn));
        }
        if (resp.tip_amount && parseInt(resp.tip_amount, 10) > 0) {
            lines.push(_t("Tip: %s", this._money(resp.tip_amount)));
        }
        if (state === "partial" && resp.partial_amount) {
            lines.push(_t("Approved (partial): %s", this._money(resp.partial_amount)));
        }
        this._setResult(ok, item.label, lines);
    }

    async cancelInflight() {
        this._stopPolling();
        const reqTxnId = this._reqTxnId;
        if (reqTxnId) {
            try {
                await rpc("/pos_valor/menu/cancel", {
                    terminal_id: this.state.terminalId,
                    req_txn_id: reqTxnId,
                });
            } catch (err) {
                console.error("Valor menu cancel failed", err);
            }
        }
        this.state.busy = false;
        this.state.statusText = "";
        this._setResult(false, _t("Cancelled"), [_t("Operation cancelled.")]);
    }

    _stopPolling() {
        if (this._pollHandle) {
            clearInterval(this._pollHandle);
            this._pollHandle = null;
        }
    }
}

patch(ControlButtons.prototype, {
    /** Open the Valor Terminal menu, resolving the POS's terminal(s) first. */
    async clickValorTerminal() {
        // If launched from the "Actions" popup, close it before opening ours.
        this.props.close?.();
        let terminals = [];
        try {
            const r = await rpc("/pos_valor/menu/terminals", {
                config_id: this.pos.config.id,
            });
            terminals = (r && r.terminals) || [];
        } catch (err) {
            console.error("Valor terminals lookup failed", err);
        }
        if (!terminals.length) {
            this.dialog.add(AlertDialog, {
                title: _t("Valor Terminal"),
                body: _t("No Valor terminal is configured for this POS."),
            });
            return;
        }
        this.dialog.add(ValorTerminalMenu, { terminals });
    },
});
