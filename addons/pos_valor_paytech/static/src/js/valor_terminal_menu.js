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
 *       * TCP terminal (resp.direct) -> relay the payload through the counter
 *         agent, then POST the reply to /pos_valor/menu/local_record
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
import { PaymentValor } from "@pos_valor_paytech/js/valor_payment";

// The payment driver's agent helpers never touch `this`, so the menu reuses
// them as-is rather than keeping a second copy of the agent protocol.
const agentHelpers = PaymentValor.prototype;
// The terminal can take up to ~180s (card, PIN, receipt printing).
const DIRECT_TIMEOUT_SEC = 185;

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
            // True while a TCP op is in flight: it can only be cancelled on
            // the terminal keypad, so the Cancel button is hidden.
            direct: false,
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
        this._cancelRequested = false;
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
            if (resp.direct) {
                await this._runDirect(item, resp);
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
            this.state.direct = false;
            this.state.statusText = "";
            this._reqTxnId = null;
        }
    }

    // ---------- TCP terminal (through the counter agent) ----------

    /**
     * Run a prepared TCP op: `prep` is the /pos_valor/menu/run reply
     * ({direct, agent_url, ip, port, payload, req_txn_id, bare_result_ok}
     * or {direct, check} for Device Status).
     */
    async _runDirect(item, prep) {
        if (this._cancelRequested) {
            // Cancelled before the payload left: the terminal saw nothing.
            await agentHelpers._reportDirectFailure(
                prep, _t("Cancelled in the POS before it was sent to the terminal."), false);
            return;
        }
        this.state.direct = true;
        if (prep.check) {
            this.state.statusText = _t("Checking the terminal from this PC…");
            return this._checkTcp(item, prep);
        }
        this.state.statusText = _t(
            "Waiting for the terminal… To stop, cancel on the terminal keypad.");
        const agentPrep = { ...prep, mode: "local" };

        let agentResp;
        try {
            agentResp = await agentHelpers._callAgent(agentPrep, DIRECT_TIMEOUT_SEC);
        } catch (err) {
            // Never got as far as the agent: the terminal saw nothing.
            await agentHelpers._reportDirectFailure(
                agentPrep, err.message || String(err), false);
            this._setResult(false, item.label, [
                _t("Could not reach the Valor bridge agent at %s. Make sure it " +
                   "is running on this PC. (%s)", prep.agent_url, err.message || err),
            ]);
            return;
        }
        if (!agentResp || !agentResp.ok) {
            const error = (agentResp && agentResp.error) || _t("no response");
            await agentHelpers._reportDirectFailure(
                agentPrep, error, agentHelpers._mayHaveReachedTerminal(error));
            this._setResult(false, item.label, [error]);
            return;
        }

        let rec;
        try {
            rec = await rpc("/pos_valor/menu/local_record", {
                terminal_id: this.state.terminalId,
                op: item.op,
                req_txn_id: prep.req_txn_id || false,
                response: agentResp.response,
            });
        } catch (err) {
            // The terminal DID answer; only writing it down failed. Flag the
            // row for a human rather than leave it looking in flight.
            console.error("Valor device reply that was NOT recorded:",
                          JSON.stringify(agentResp.response));
            await agentHelpers._reportDirectFailure(
                agentPrep, _t("the terminal replied but Odoo could not record it: %s",
                              err.message || err), true);
            this._setResult(false, item.label, [
                _t("Could not record the terminal's answer: %s", err.message || err),
            ]);
            return;
        }
        if (!rec.success) {
            console.error("Valor device reply that was NOT recorded:",
                          JSON.stringify(agentResp.response));
            this._setResult(false, item.label, [rec.error || _t("Failed")]);
            return;
        }
        this._renderDirectResult(item, rec);
    }

    async _checkTcp(item, prep) {
        let res;
        let data = null;
        try {
            res = await fetch(`${prep.agent_url}/valor/tcp/check`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ ip: prep.ip, port: prep.port }),
            });
            data = await res.json().catch(() => null);
        } catch (err) {
            this._setResult(false, item.label, [
                _t("Could not reach the Valor bridge agent at %s. (%s)",
                   prep.agent_url, err.message || err),
            ]);
            return;
        }
        if (data && data.service === "valor-agent" && res.status === 404) {
            this._setResult(false, item.label, [
                _t("The Valor agent on %s is too old to check TCP terminals. " +
                   "Update valor-agent to 1.8.0 or later.", prep.agent_url),
            ]);
            return;
        }
        if (!data || !Object.prototype.hasOwnProperty.call(data, "ok")) {
            this._setResult(false, item.label, [
                _t("Something other than the Valor agent answered on %s.",
                   prep.agent_url),
            ]);
            return;
        }
        this._setResult(Boolean(data.ok), item.label, [
            data.ok ? data.message : data.error,
            `${prep.ip}:${prep.port}` + (data.ms !== undefined ? ` (${data.ms} ms)` : ""),
        ]);
    }

    _renderDirectResult(item, rec) {
        const ok = ["approved", "partial"].includes(rec.state);
        const norm = rec.normalized || {};
        const raw = rec.response || {};
        const money = (v) => (v === null || v === undefined ? "" : Number(v).toFixed(2));
        const lines = [
            _t("Status: %s", String(rec.state).toUpperCase()) +
                (rec.message ? ` — ${rec.message}` : ""),
            `${norm.card_brand || ""} ${norm.masked_pan || ""}`.trim(),
        ];
        if (norm.auth_code) {
            lines.push(_t("Approval: %s", norm.auth_code));
        }
        if (norm.amount !== null && norm.amount !== undefined) {
            lines.push(_t("Amount: %s", money(norm.amount)));
        }
        if (norm.tip_amount) {
            lines.push(_t("Tip: %s", money(norm.tip_amount)));
        }
        if (norm.tran_no) {
            lines.push(_t("Tran No: %s", norm.tran_no));
        }
        if (norm.txn_id) {
            lines.push(_t("Txn ID: %s", norm.txn_id));
        }
        if (norm.rrn) {
            lines.push(_t("RRN: %s", norm.rrn));
        }
        if (norm.batch_no) {
            lines.push(_t("Batch: %s", norm.batch_no));
        }
        if (raw.TOTAL_TRAN_COUNT) {
            lines.push(_t("Transactions: %s", raw.TOTAL_TRAN_COUNT));
        }
        // EBT / gift balances come back in cents under *_BAL_AMOUNT.
        for (const [key, value] of Object.entries(raw)) {
            if (key.endsWith("_BAL_AMOUNT")) {
                lines.push(`${key.replace(/_/g, " ")}: ${this._money(value)}`);
            }
        }
        if (rec.state === "partial" && norm.amount) {
            lines.push(_t("Approved (partial): %s", money(norm.amount)));
        }
        this._setResult(ok, item.label, lines);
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
        // Cancel can be pressed while /pos_valor/menu/run is still answering,
        // before anyone knows the terminal is on TCP. _runDirect checks this
        // so nothing is then sent to a terminal the cashier walked away from.
        this._cancelRequested = true;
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
