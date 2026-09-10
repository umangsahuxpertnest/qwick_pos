/** @odoo-module **/

/**
 * Valor Paytech PaymentInterface for Odoo 18 POS.
 *
 * Lifecycle:
 *   1. Cashier clicks "Send Payment" -> send_payment_request()
 *   2. We POST /pos_valor/publish -> terminal shows amount and prompts
 *   3. We poll /pos_valor/status every N ms until done
 *   4. We resolve true (approved) or false (declined/cancelled/timeout)
 *
 * Cancel (abort an in-flight prompt):
 *   - Cashier clicks "Cancel" -> send_payment_cancel() -> /pos_valor/cancel
 *
 * Reversal (void a payment line that was already 'done'):
 *   - POS removes a done line -> send_payment_reversal() -> /pos_valor/void
 *
 * Transaction routing:
 *   The (TRAN_MODE, TRAN_CODE) pair is derived from the payment method's
 *   `valor_tran_mode` (credit/debit/ebt_food/ebt_cash/gift/cash) and the sign
 *   of the amount: amount >= 0 -> SALE (code 1), amount < 0 -> REFUND (code 5).
 */
import { PaymentInterface } from "@point_of_sale/app/payment/payment_interface";
import { register_payment_method } from "@point_of_sale/app/store/pos_store";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { rpc } from "@web/core/network/rpc";
import { _t } from "@web/core/l10n/translation";

// valor_tran_mode (payment method) -> spec TRAN_MODE (p.14)
const TRAN_MODE_BY_NAME = {
    credit: "1",
    debit: "2",
    ebt_food: "3",
    ebt_cash: "4",
    gift: "5",
    cash: "6",
};
const TRAN_CODE_SALE = "1";
const TRAN_CODE_REFUND = "5";

// Sentinel prefixed to a Valor payment line's receipt `ticket` so the receipt
// template can render Valor card lines (and strip the marker before printing).
export const VALOR_RECEIPT_TAG = "__VALOR_CARD__";

export class PaymentValor extends PaymentInterface {
    setup() {
        super.setup(...arguments);
        this.pollingHandle = null;
        this.currentReqTxnId = null;
        // Set while a direct (Local TCP / USB) transaction is in flight. Direct
        // modes are a single blocking round-trip with no remote cancel, so the
        // cashier cancels on the terminal keypad — send_payment_cancel is a
        // no-op in that case.
        this.currentIsDirect = false;
    }

    /**
     * Called by POS when the cashier confirms the payment.
     * Must return a Promise<boolean>: true if approved, false otherwise.
     */
    async send_payment_request(uuid) {
        await super.send_payment_request(uuid);
        const order = this.pos.get_order();
        const payment_line = order.get_paymentline_by_uuid(uuid)
            || order.get_selected_paymentline();
        if (!payment_line) {
            return false;
        }
        payment_line.set_payment_status("waiting");

        const paymentMethod = payment_line.payment_method_id;
        const amount = payment_line.get_amount();

        const tranMode = TRAN_MODE_BY_NAME[paymentMethod.valor_tran_mode || "credit"]
            || "1";
        const tranCode = amount < 0 ? TRAN_CODE_REFUND : TRAN_CODE_SALE;

        try {
            const publishResp = await rpc("/pos_valor/publish", {
                payment_method_id: paymentMethod.id,
                amount: amount,
                tran_mode: tranMode,
                tran_code: tranCode,
                tags: this._buildTags(paymentMethod),
                pos_order_uid: order.uid,
            });

            if (!publishResp.success) {
                this._showError(_t("Failed to start payment: %s",
                    publishResp.error || ""));
                payment_line.set_payment_status("retry");
                return false;
            }

            this.currentReqTxnId = publishResp.req_txn_id;
            payment_line.transaction_id = publishResp.req_txn_id;

            // Direct (Local TCP / USB) terminal: relay the payload through the
            // counter-PC bridge agent instead of polling the cloud.
            if (publishResp.mode === "local" || publishResp.mode === "usb") {
                this.currentIsDirect = true;
                return await this._runDirect(
                    paymentMethod, payment_line, publishResp);
            }

            // Cloud: poll until approved/declined/timeout
            this.currentIsDirect = false;
            return await this._pollStatus(paymentMethod, payment_line);
        } catch (err) {
            console.error("Valor publish failed", err);
            this._showError(_t("Valor payment failed: %s", err.message || err));
            payment_line.set_payment_status("retry");
            return false;
        }
    }

    async send_payment_cancel(order, uuid) {
        await super.send_payment_cancel(order, uuid);
        this._stopPolling();
        if (!this.currentReqTxnId) {
            return true;
        }
        // Direct (Local TCP / USB) mode is one blocking round-trip with no
        // remote cancel — the cashier must cancel/complete on the terminal.
        if (this.currentIsDirect) {
            this._showInfo(_t(
                "Please cancel or finish the transaction on the terminal " +
                "itself — it can't be cancelled remotely in direct mode."));
            return true;
        }
        const payment_line = order.get_paymentline_by_uuid(uuid)
            || order.get_selected_paymentline();
        const paymentMethod = payment_line ? payment_line.payment_method_id : null;
        if (!paymentMethod) {
            return true;
        }
        try {
            await rpc("/pos_valor/cancel", {
                payment_method_id: paymentMethod.id,
                req_txn_id: this.currentReqTxnId,
            });
        } catch (err) {
            console.error("Valor cancel failed", err);
        }
        this.currentReqTxnId = null;
        return true;
    }

    /**
     * Void a payment line that was already approved ('done') but is being
     * removed before the order is finalised / batch is settled.
     */
    async send_payment_reversal(uuid) {
        await super.send_payment_reversal(uuid);
        const order = this.pos.get_order();
        const payment_line = order.get_paymentline_by_uuid(uuid);
        if (!payment_line) {
            return false;
        }
        const paymentMethod = payment_line.payment_method_id;
        const reqTxnId = payment_line.transaction_id || this.currentReqTxnId;
        if (!reqTxnId) {
            return false;
        }
        try {
            const resp = await rpc("/pos_valor/void", {
                payment_method_id: paymentMethod.id,
                req_txn_id: reqTxnId,
            });
            if (resp.success && resp.approved) {
                payment_line.set_payment_status("reversed");
                return true;
            }
            this._showError(_t("Could not void the transaction: %s",
                (resp.response && resp.response.desc) || resp.error || ""));
            return false;
        } catch (err) {
            console.error("Valor void failed", err);
            this._showError(_t("Valor void failed: %s", err.message || err));
            return false;
        }
    }

    // ---------- direct (Local TCP / USB) flow ----------

    /**
     * Relay a prepared direct-mode transaction through the counter-PC bridge
     * agent, then hand the raw device reply back to Odoo to normalize + audit.
     *
     * `prep` is the /pos_valor/publish response for a direct terminal:
     *   local: { mode:'local', payload, agent_url, ip, port, req_txn_id }
     *   usb:   { mode:'usb', payload, agent_url, serial_port, baud, req_txn_id }
     *
     * Unlike the cloud path there is no polling: the agent holds the connection
     * open until the terminal replies (up to ~180s), so this is a single
     * request/response.
     */
    async _runDirect(paymentMethod, payment_line, prep) {
        // The terminal can take up to ~180s (card insert, PIN, tip, signature).
        const timeoutSec = Math.max(
            paymentMethod.valor_timeout_seconds || 90, 185);

        let agentResp;
        try {
            agentResp = await this._callAgent(prep, timeoutSec);
        } catch (err) {
            console.error("Valor bridge agent call failed", err);
            this._showError(_t(
                "Could not reach the Valor bridge agent at %s. Make sure the " +
                "agent is running on this PC and the terminal is connected " +
                "and in listening mode. (%s)",
                prep.agent_url, err.message || err));
            payment_line.set_payment_status("retry");
            return false;
        }

        if (!agentResp || !agentResp.ok) {
            this._showError(_t("Terminal error: %s",
                (agentResp && agentResp.error) || _t("no response")));
            payment_line.set_payment_status("retry");
            return false;
        }

        // Send the raw device reply to Odoo to normalize + update the audit log.
        let recordResp;
        try {
            recordResp = await rpc("/pos_valor/local/record", {
                payment_method_id: paymentMethod.id,
                req_txn_id: prep.req_txn_id,
                response: agentResp.response,
            });
        } catch (err) {
            console.error("Valor local record failed", err);
            this._showError(_t("Could not record the transaction result: %s",
                err.message || err));
            payment_line.set_payment_status("retry");
            return false;
        }

        if (!recordResp.success) {
            this._showError(_t("Payment failed: %s", recordResp.error || ""));
            payment_line.set_payment_status("retry");
            return false;
        }

        const state = recordResp.state;
        const norm = recordResp.normalized || {};

        if (state === "approved") {
            this._writeBackResponse(payment_line, norm);
            this._applyTip(payment_line, norm);
            payment_line.set_payment_status("done");
            return true;
        }
        if (state === "partial") {
            // Direct mode has no remote reversal, so _handlePartialApproval
            // records the already-captured partial as a split tender (it keys
            // off this.currentIsDirect) instead of falsely claiming a reversal.
            return await this._handlePartialApproval(
                paymentMethod, payment_line, norm);
        }
        if (state === "declined") {
            this._showError(_t("Payment declined: %s",
                this._describeResult(norm, recordResp.response)));
            payment_line.set_payment_status("retry");
            return false;
        }
        this._showError(_t("Terminal error: %s",
            this._describeResult(norm, recordResp.response)));
        payment_line.set_payment_status("retry");
        return false;
    }

    /**
     * Describe a device reply that Odoo could not classify as an approval.
     *
     * Never returns an empty string: a bare "Terminal error:" with nothing
     * after it tells the cashier nothing and tells support even less. If the
     * reply carries no description we surface whatever it DID contain.
     */
    _describeResult(norm, raw) {
        const desc = (norm && (norm.response_desc || norm.error_msg)) || "";
        if (desc) {
            return desc;
        }
        const r = raw || {};
        // A bare acknowledgement mistaken for a result. This is the signature
        // of an out-of-date bridge agent -- the terminal answers twice and
        // ack-skipping only landed in agent 1.4.0.
        if (r.MSG && !r.AUTH_RSP_TEXT && !r.CODE) {
            return _t(
                'the terminal only acknowledged the request ("%s") and never ' +
                'sent a result. The bridge agent on this PC is out of date -- ' +
                'check http://localhost:8090/valor/ping reports 1.4.0 or later.',
                r.MSG);
        }
        const bits = [];
        if (r.STATE !== undefined) {
            bits.push(String(r.STATE) === "-1"
                ? _t("cancelled or timed out on the terminal (STATE=-1)")
                : `STATE=${r.STATE}`);
        }
        if (r.AUTH_RSP_TEXT) {
            bits.push(r.AUTH_RSP_TEXT);
        }
        if (r.CODE) {
            bits.push(`CODE=${r.CODE}`);
        }
        if (bits.length) {
            return bits.join(", ");
        }
        const dump = JSON.stringify(r);
        return dump && dump !== "{}" ? dump.slice(0, 300)
                                     : _t("the terminal sent no details");
    }

    /**
     * POST the device payload to the bridge agent over HTTP, choosing the
     * transport endpoint/body from the prepared transaction:
     *   usb   -> POST /valor/usb/transact {port, baud, payload, timeout}
     *   local -> POST /valor/transact     {ip, port, payload, timeout}
     */
    async _callAgent(prep, timeoutSec) {
        const isUsb = prep.mode === "usb";
        const endpoint = isUsb ? "/valor/usb/transact" : "/valor/transact";
        const body = isUsb
            ? {
                  // null/blank tells the agent to auto-detect the COM port.
                  port: prep.serial_port || null,
                  baud: prep.baud || 9600,
                  payload: prep.payload,
                  timeout: timeoutSec,
              }
            : {
                  ip: prep.ip,
                  port: prep.port,
                  payload: prep.payload,
                  timeout: timeoutSec,
              };

        const controller = new AbortController();
        // Give the HTTP call a little more headroom than the terminal timeout.
        const abortHandle = setTimeout(
            () => controller.abort(), (timeoutSec + 15) * 1000);
        try {
            const res = await fetch(prep.agent_url + endpoint, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body),
                signal: controller.signal,
            });
            if (!res.ok) {
                throw new Error(`agent HTTP ${res.status}`);
            }
            return await res.json();
        } finally {
            clearTimeout(abortHandle);
        }
    }

    // ---------- internal helpers ----------

    /** Build the per-transaction request tags from the payment method config. */
    _buildTags(paymentMethod) {
        const tags = {};
        if (paymentMethod.valor_tip_on_terminal) {
            tags.TIP_ENTRY = "1";
            tags.TIP_EDITABLE = paymentMethod.valor_tip_editable ? "1" : "0";
        }
        if (paymentMethod.valor_paper_receipt) {
            tags.PAPER_RECEIPT = String(paymentMethod.valor_paper_receipt);
        }
        if (paymentMethod.valor_signature) {
            tags.SIGNATURE = "1";
        }
        return tags;
    }

    _pollStatus(paymentMethod, payment_line) {
        return new Promise((resolve) => {
            const interval = paymentMethod.valor_poll_interval_ms || 2000;
            const timeoutMs = (paymentMethod.valor_timeout_seconds || 90) * 1000;
            const startedAt = Date.now();

            const tick = async () => {
                if (Date.now() - startedAt > timeoutMs) {
                    this._stopPolling();
                    this._showError(_t("Valor terminal timed out"));
                    payment_line.set_payment_status("retry");
                    resolve(false);
                    return;
                }

                try {
                    const resp = await rpc("/pos_valor/status", {
                        payment_method_id: paymentMethod.id,
                        req_txn_id: this.currentReqTxnId,
                    });

                    if (!resp.success) {
                        this._stopPolling();
                        this._showError(_t("Status check failed: %s", resp.error || ""));
                        payment_line.set_payment_status("retry");
                        resolve(false);
                        return;
                    }

                    const state = resp.state;
                    // The backend now returns a flattened `normalized` block
                    // (card_brand/masked_pan/auth_code/txn_id/rrn/...). Fall back
                    // to {} so the helpers below never read from the raw shape.
                    const norm = resp.normalized || {};

                    if (state === "approved") {
                        this._stopPolling();
                        this._writeBackResponse(payment_line, norm);
                        this._applyTip(payment_line, norm);
                        payment_line.set_payment_status("done");
                        resolve(true);
                    } else if (state === "partial") {
                        this._stopPolling();
                        const handled = await this._handlePartialApproval(
                            paymentMethod, payment_line, norm);
                        resolve(handled);
                    } else if (state === "declined") {
                        this._stopPolling();
                        this._showError(_t("Payment declined: %s",
                            norm.response_desc || ""));
                        payment_line.set_payment_status("retry");
                        resolve(false);
                    } else if (state === "cancelled") {
                        this._stopPolling();
                        payment_line.set_payment_status("retry");
                        resolve(false);
                    } else if (state === "error" || state === "timeout") {
                        this._stopPolling();
                        this._showError(_t("Terminal error: %s",
                            norm.response_desc || norm.error_msg || ""));
                        payment_line.set_payment_status("retry");
                        resolve(false);
                    }
                    // else "sent" / "waiting" / "draft" — keep polling
                } catch (err) {
                    console.error("Valor status poll failed", err);
                }
            };

            this.pollingHandle = setInterval(tick, interval);
            tick(); // fire one immediately
        });
    }

    async _handlePartialApproval(paymentMethod, payment_line, norm) {
        const mode = paymentMethod.valor_partial_approval_mode || "auto_reverse";
        // `norm.amount` is already in dollars (cents converted server-side).
        const partialAmount = Number(norm.amount || 0);

        // Direct (Local TCP / USB) terminals: the partial amount is ALREADY
        // captured on the device and there is no remote reversal, so we must
        // never tell the cashier it was "reversed" (that would double-charge
        // the customer when they re-tender the full amount). Record the
        // captured partial as a split tender and keep the order open; if the
        // merchant really wants to reverse, they void on the terminal keypad.
        if (this.currentIsDirect) {
            payment_line.set_amount(partialAmount);
            this._writeBackResponse(payment_line, norm);
            payment_line.set_payment_status("done");
            this._showInfo(_t(
                "Partial approval: $%s was charged on the terminal. Collect " +
                "the remaining balance with another tender. To reverse " +
                "instead, void the charge on the terminal keypad.",
                partialAmount.toFixed(2)));
            return true;
        }

        if (mode === "auto_reverse") {
            // Auto-void the partial charge and treat as decline
            try {
                await rpc("/pos_valor/cancel", {
                    payment_method_id: paymentMethod.id,
                    req_txn_id: this.currentReqTxnId,
                });
            } catch (err) {
                console.error("Auto-reverse failed", err);
            }
            this._showError(_t(
                "Insufficient funds — only $%s available. Transaction reversed. " +
                "Please use another payment method.", partialAmount.toFixed(2)));
            payment_line.set_payment_status("retry");
            return false;
        }

        // Split-tender: accept the partial amount, keep order open
        payment_line.set_amount(partialAmount);
        this._writeBackResponse(payment_line, norm);
        payment_line.set_payment_status("done");
        this._showInfo(_t(
            "Partial approval: $%s approved. Please tender the remaining amount.",
            partialAmount.toFixed(2)));
        return true;
    }

    _writeBackResponse(payment_line, norm) {
        if (!payment_line || !norm) {
            return;
        }
        payment_line.card_type = norm.card_brand || "";
        payment_line.cardholder_name = (norm.card_holder_name || "").trim();
        payment_line.transaction_id = norm.txn_id || this.currentReqTxnId;
        // Store extra refs for any downstream use.
        payment_line.valor_response = norm;
        // Attach the card details to the printed receipt. Odoo renders a
        // payment line's `ticket` text (set via set_receipt_info) inside a
        // <pre> block on the customer receipt.
        const info = this._buildReceiptInfo(norm);
        if (info && typeof payment_line.set_receipt_info === "function") {
            payment_line.set_receipt_info(info);
        }
    }

    /**
     * Build the card-payment block that prints on the receipt for a Valor
     * card transaction. The leading VALOR_RECEIPT_TAG sentinel lets the
     * receipt template pick out Valor payment lines (and is stripped before
     * printing). Only non-empty fields are included.
     */
    _buildReceiptInfo(norm) {
        const rows = [];
        const add = (label, value) => {
            if (value !== undefined && value !== null && String(value).trim() !== "") {
                rows.push(`${label} :${String(value).trim()}`);
            }
        };
        add("TYPE", norm.tran_type);
        add("ACCT#", norm.masked_pan);
        add("ENTRY", norm.entry_mode);
        add("AUTH", norm.auth_code);
        add("RESULT", norm.auth_text);
        add("APPNM", norm.card_brand);
        add("AID", norm.aid);
        add("TVR", norm.tvr);
        add("REF#", norm.rrn);
        add("TXN ID", norm.txn_id);
        if (Number(norm.tip_amount) > 0) {
            add("TIP", Number(norm.tip_amount).toFixed(2));
        }
        if (!rows.length) {
            return "";
        }
        return VALOR_RECEIPT_TAG + "\n" + rows.join("\n");
    }

    /**
     * If the terminal collected a tip, surface it on the payment line and,
     * when the restaurant tip flow is available, fold it into the order.
     * The terminal returns TIP_AMOUNT in cents.
     */
    _applyTip(payment_line, norm) {
        // `norm.tip_amount` is already in dollars (converted server-side).
        const tip = Number(norm.tip_amount || 0);
        if (!tip || tip <= 0) {
            return;
        }
        payment_line.valor_tip = tip;
        const order = this.pos.get_order();
        // pos_restaurant adds set_tip(); use it when present so order totals
        // stay consistent, otherwise just record the tip on the line.
        if (typeof order.set_tip === "function") {
            try {
                order.set_tip(tip);
            } catch (err) {
                console.error("Valor: failed to apply tip to order", err);
            }
        }
        // Capture the full amount the terminal actually charged.
        payment_line.set_amount(payment_line.get_amount() + tip);
    }

    _stopPolling() {
        if (this.pollingHandle) {
            clearInterval(this.pollingHandle);
            this.pollingHandle = null;
        }
    }

    _showError(msg) {
        this.env.services.dialog.add(AlertDialog, {
            title: _t("Valor Payment"),
            body: msg,
        });
    }

    _showInfo(msg) {
        this.env.services.dialog.add(AlertDialog, {
            title: _t("Valor Payment"),
            body: msg,
        });
    }
}

/**
 * Register this PaymentInterface so POS uses it when a payment method has
 * `use_payment_terminal === 'valor'`. PAX keeps its own 'pax' registration;
 * the two are fully independent — selecting one terminal type on a payment
 * method routes to exactly that driver.
 */
register_payment_method("valor", PaymentValor);
