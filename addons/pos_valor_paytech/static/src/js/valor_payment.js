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
/**
 * Decide whether the program that answered the bridge-agent port is actually
 * the Valor agent, and if not, say which one it is and what to do about it.
 *
 * Returns "" when the reply looks like the Valor agent, otherwise a complete
 * sentence for the cashier/technician.
 *
 * This exists because the cash-drawer agent used to default to port 8090 as
 * well. Both agents auto-start at login, only one can own a port, and the
 * loser died -- so stopping the cash drawer was what made card payments start
 * working. Diagnosing that from "Terminal error: no response" is impossible.
 */
function _identifyForeignAgent(res, data) {
    const service = data && typeof data.service === "string" ? data.service : "";
    if (service === "valor-agent") {
        return "";
    }
    // Our own agent always answers /valor/* with an "ok" key, on every path
    // and every error. A body without one did not come from it.
    const looksLikeValor = data && Object.prototype.hasOwnProperty.call(data, "ok");

    if (service === "cash-drawer-agent" || /unknown route/i.test((data && data.message) || "")) {
        return _t(
            "the CASH-DRAWER agent is using this port, not the Valor agent. " +
                "Both cannot share a port. Either upgrade to valor-agent " +
                "1.7.0+ (it opens the cash drawer itself, so the separate " +
                "drawer agent is not needed) or move the drawer agent to " +
                "port 8091 with:  drawer-agent.ps1 -Port 8091"
        );
    }
    if (!looksLikeValor && res.status === 404) {
        return _t(
            "something is listening on this port but it is not the Valor " +
                "agent (it answered 404). Check what is running on the port, " +
                "then restart valor-agent."
        );
    }
    if (!looksLikeValor && res.ok) {
        return _t(
            "another program answered on the Valor agent's port. Close it, or " +
                "start valor-agent on a free port with --port and set the same " +
                "port as the Bridge Agent URL on the terminal in Odoo."
        );
    }
    return "";
}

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
            // The POS never got as far as the agent, so the TERMINAL never saw
            // the payload and no money moved. Close the audit row out, or it
            // sits at 'sent' forever looking like a sale the processor lost.
            await this._reportDirectFailure(prep, err.message || String(err),
                                            false);
            this._showError(_t(
                "Could not reach the Valor bridge agent at %s. Make sure the " +
                "agent is running on this PC and the terminal is connected " +
                "and in listening mode. (%s)",
                prep.agent_url, err.message || err));
            payment_line.set_payment_status("retry");
            return false;
        }

        if (!agentResp || !agentResp.ok) {
            const agentError = (agentResp && agentResp.error) || _t("no response");
            // The agent answered, so it DID talk to the terminal. Whether the
            // card was charged is unknown -- the agent says so explicitly when
            // the terminal acknowledged and then went quiet. Record that as
            // "outcome unknown", never as a clean failure.
            await this._reportDirectFailure(prep, agentError,
                                            this._mayHaveReachedTerminal(agentError));
            this._showError(_t("Terminal error: %s", agentError));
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
            // The terminal DID answer -- we simply could not write the result
            // down. This is the one case where the card has most likely been
            // charged, so it must be flagged for a human, not filed as an
            // error. Keep the raw device reply in the console for support.
            console.error("Valor device reply that was NOT recorded:",
                          JSON.stringify(agentResp.response));
            await this._reportDirectFailure(
                prep,
                _t("the terminal replied but Odoo could not record it: %s",
                   err.message || err),
                true);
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
     * Did the payload plausibly reach the terminal before this failed?
     *
     * Decides between "no money moved" and "outcome unknown", so it is
     * deliberately pessimistic: anything that is not clearly a
     * never-got-to-the-device error is treated as possibly charged. The agent
     * names the two unambiguous cases in its own error text.
     */
    _mayHaveReachedTerminal(agentError) {
        const text = String(agentError || "").toLowerCase();
        // The agent could not even open the port / find the device: the
        // terminal certainly never saw the payload.
        const neverSent = [
            "no serial ports found",
            "could not identify the terminal",
            "multiple candidate terminal ports",
            "pyserial is not installed",
            "cannot open",
            "missing terminal",
            "missing or invalid",
            "a card payment is already running",
            // TCP: the agent could not open a connection to the terminal, so
            // nothing was sent (refused, wrong IP, different network).
            "could not connect to the terminal",
        ];
        if (neverSent.some((m) => text.includes(m))) {
            return false;
        }
        // Everything else -- notably "acknowledged the request but sent no
        // transaction response" -- may have been taken by the device.
        return true;
    }

    /**
     * Close out the audit row for a direct attempt that produced no result.
     *
     * Never throws: this is bookkeeping, and it must not turn a failed payment
     * into a broken payment screen. A lost report leaves the row where it was.
     */
    async _reportDirectFailure(prep, reason, reachedTerminal) {
        if (!prep || !prep.req_txn_id) {
            return;
        }
        try {
            await rpc("/pos_valor/local/fail", {
                req_txn_id: prep.req_txn_id,
                reason: String(reason || "").slice(0, 255),
                reached_terminal: Boolean(reachedTerminal),
            });
        } catch (err) {
            console.error("Could not report the Valor direct failure", err);
        }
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
                  // Only the Valor Terminal menu's Reprint sets this; a
                  // payment never does (see the agent's _is_ack_frame).
                  ...(prep.bare_result_ok ? { bare_result_ok: true } : {}),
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
            const text = await res.text();
            let data = null;
            try {
                data = JSON.parse(text);
            } catch {
                data = null;
            }

            // Something IS listening on the agent's port -- but is it the
            // Valor agent? For a long time the cash-drawer agent defaulted to
            // the SAME port (8090) and answered every unknown path with
            // HTTP 200 {"success": false, "message": "unknown route"}. The
            // card flow read that as a terminal that had said nothing and
            // showed "Terminal error: no response", so a port collision was
            // reported to the cashier as a broken card machine.
            const foreign = _identifyForeignAgent(res, data);
            if (foreign) {
                throw new Error(foreign);
            }

            if (!res.ok) {
                throw new Error(`agent HTTP ${res.status}`);
            }
            if (!data) {
                throw new Error(
                    _t("the agent replied with something that is not JSON: %s",
                       text.slice(0, 200) || _t("an empty body")));
            }
            return data;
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
