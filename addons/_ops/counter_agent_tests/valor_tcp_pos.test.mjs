// Tests the POS side of the Valor TCP connection mode against REAL HTTP
// servers: what the payment driver and the Valor Terminal menu send to the
// counter agent, and how they file every outcome. The agent side of the same
// conversation is covered by test_valor_agent.py (TcpProtocol ... TcpHttpRoutes).
import http from "node:http";
import assert from "node:assert";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const JS = path.join(REPO, "pos_valor_paytech/static/src/js");
const payRaw = fs.readFileSync(path.join(JS, "valor_payment.js"), "utf8");
const menuRaw = fs.readFileSync(path.join(JS, "valor_terminal_menu.js"), "utf8");

function between(src, start, end) {
    const i = src.indexOf(start);
    const j = src.indexOf(end, i + 1);
    assert.ok(i >= 0 && j > i, `could not extract ${start.trim()}`);
    return src.slice(i, j);
}

const helper = between(payRaw, "function _identifyForeignAgent", "const TRAN_MODE_BY_NAME");
// _mayHaveReachedTerminal, _reportDirectFailure, _describeResult, _callAgent
const payMethods = between(payRaw, "    _mayHaveReachedTerminal(agentError) {",
                           "    // ---------- internal helpers ----------");
const menuResult = between(menuRaw, "    _setResult(ok, title, lines) {", "    async runOp(item) {");
// _runDirect, _checkTcp, _renderDirectResult
const menuDirect = between(menuRaw, "    async _runDirect(item, prep) {", "    _poll(item) {");

const mod = await import("data:text/javascript," + encodeURIComponent(`
const _t = (s, ...a) => { let i = 0; return String(s).replace(/%s/g, () => String(a[i++])); };
const rpc = (route, params) => globalThis.__rpc(route, params);
${helper}
class PV {
${payMethods}
}
const agentHelpers = PV.prototype;
const DIRECT_TIMEOUT_SEC = 5;
class Menu {
    constructor() {
        this.state = { terminalId: "7", direct: false, statusText: "", result: null };
    }
${menuResult}
${menuDirect}
}
export { PV, Menu };
`));

// --- harness ---------------------------------------------------------------
const AGENT_PORT = 18098;
const AGENT = `http://127.0.0.1:${AGENT_PORT}`;
let rpcCalls = [];
let rpcReply = async () => ({ success: true });
globalThis.__rpc = async (route, params) => {
    rpcCalls.push({ route, params });
    return rpcReply(route, params);
};

const json = (res, status, obj) => {
    const b = JSON.stringify(obj);
    res.writeHead(status, { "Content-Type": "application/json", "Content-Length": Buffer.byteLength(b) });
    res.end(b);
};
// A fake agent that records every request and answers with `answer(url, body)`.
async function withAgent(answer, fn) {
    const seen = [];
    const srv = http.createServer((req, res) => {
        let b = "";
        req.on("data", (c) => (b += c));
        req.on("end", () => {
            const body = b ? JSON.parse(b) : null;
            seen.push({ url: req.url, method: req.method, body });
            const [status, obj] = answer(req.url, body);
            json(res, status, obj);
        });
    });
    await new Promise((r) => srv.listen(AGENT_PORT, "127.0.0.1", r));
    try {
        return await fn(seen);
    } finally {
        await new Promise((r) => srv.close(r));
    }
}

const TCP_PREP = {
    mode: "local", agent_url: AGENT, ip: "192.168.1.50", port: 5000,
    payload: { TRAN_MODE: "1", TRAN_CODE: "1", AMOUNT: "1250" }, req_txn_id: "R1",
};
const APPROVED = {
    STATE: "0", TRAN_TYPE: "CREDIT", AMOUNT: "1250", AUTH_RSP_TEXT: "APPROVE", CODE: "801046",
    MASKED_PAN: "3703 **** **** 3576", ISSUER: "AMEX", TRAN_NO: "12", TXN_ID: "10038439743",
};
const menuPrep = (extra = {}) => ({
    success: true, direct: true, polls: false, agent_url: AGENT, ip: "192.168.1.50", port: 5000,
    payload: TCP_PREP.payload, req_txn_id: "R1", ...extra,
});
const reached = (route) => rpcCalls.filter((c) => c.route === route);

const cases = [];
const t = (id, desc, fn) => cases.push({ id, desc, fn });

// --- payment driver: what goes to the agent ---------------------------------
t("P1", "TCP payment: POST /valor/transact with exactly ip, port, payload, timeout", async () => {
    await withAgent(() => [200, { ok: true, service: "valor-agent", response: APPROVED }], async (seen) => {
        const r = await mod.PV.prototype._callAgent(TCP_PREP, 185);
        assert.strictEqual(r.response.TXN_ID, "10038439743");
        assert.strictEqual(seen[0].url, "/valor/transact");
        assert.deepStrictEqual(Object.keys(seen[0].body).sort(), ["ip", "payload", "port", "timeout"],
            "a payment must never send bare_result_ok or any USB field");
        assert.strictEqual(seen[0].body.ip, "192.168.1.50");
        assert.strictEqual(seen[0].body.port, 5000);
        assert.strictEqual(seen[0].body.timeout, 185);
    });
});

t("P2", "Reprint from the menu asks the agent for bare_result_ok", async () => {
    await withAgent(() => [200, { ok: true, service: "valor-agent", response: { STATE: "0" } }], async (seen) => {
        await mod.PV.prototype._callAgent({ ...TCP_PREP, bare_result_ok: true }, 185);
        assert.strictEqual(seen[0].body.bare_result_ok, true);
    });
});

t("P3", "USB payment body is unchanged by the TCP work", async () => {
    await withAgent(() => [200, { ok: true, service: "valor-agent", response: APPROVED }], async (seen) => {
        await mod.PV.prototype._callAgent({ mode: "usb", agent_url: AGENT, serial_port: null, baud: 9600,
                                        payload: TCP_PREP.payload, bare_result_ok: true }, 185);
        assert.strictEqual(seen[0].url, "/valor/usb/transact");
        assert.deepStrictEqual(Object.keys(seen[0].body).sort(), ["baud", "payload", "port", "timeout"]);
    });
});

t("P4", "a TCP agent error reaches the caller unchanged, not as a port collision", async () => {
    const error = "Could not connect to the terminal at 192.168.1.50:5000: the connection was refused.";
    await withAgent(() => [200, { ok: false, error }], async () => {
        const r = await mod.PV.prototype._callAgent(TCP_PREP, 185);
        assert.strictEqual(r.ok, false);
        assert.strictEqual(r.error, error);
    });
});

// --- payment driver: filing failures ----------------------------------------
const mayHaveCharged = (msg) => mod.PV.prototype._mayHaveReachedTerminal(msg);

t("F6", "TCP: nothing was sent -> no money moved", async () => {
    for (const msg of [
        "Could not connect to the terminal at 192.168.1.50:5000: the connection was refused. The terminal must be showing 'Server is Waiting for Transaction'",
        "Could not connect to the terminal at 192.168.1.50:5000: no answer within 10s. Check the IP on the terminal screen",
        "Could not connect to the terminal at till.invalid:5000: the address could not be found ([Errno -2] Name or service not known).",
        "Could not connect to the terminal at 10.0.0.9:5000: [Errno 101] Network is unreachable. Check the terminal is switched on",
        "A card payment is already running on this terminal (192.168.1.50:5000). Finish or cancel it on the terminal first.",
        "Missing or invalid terminal 'port'",
    ]) {
        assert.strictEqual(mayHaveCharged(msg), false, msg);
    }
});

t("F7", "CRITICAL - TCP: failed after sending -> outcome UNKNOWN, never 'no money moved'", async () => {
    for (const msg of [
        "Terminal acknowledged the request then closed the connection without sending a transaction response.",
        "Terminal closed the connection without a complete JSON response (got 0 bytes)",
        "Terminal did not respond within 185s",
        "[Errno 104] Connection reset by peer",
        "[WinError 10054] An existing connection was forcibly closed by the remote host",
    ]) {
        assert.strictEqual(mayHaveCharged(msg), true, msg);
    }
});

// --- Valor Terminal menu on a TCP terminal ----------------------------------
function freshMenu(reply) {
    rpcCalls = [];
    rpcReply = reply || (async () => ({ success: true }));
    return new mod.Menu();
}

t("M1", "approved sale: device reply is recorded and shown", async () => {
    const menu = freshMenu(async (route) => route === "/pos_valor/menu/local_record" ? {
        success: true, state: "approved", message: "",
        normalized: { card_brand: "AMEX", masked_pan: "3703 **** **** 3576", auth_code: "801046",
                      amount: 12.5, tran_no: "12", txn_id: "10038439743" },
        response: APPROVED,
    } : { success: true });
    await withAgent(() => [200, { ok: true, service: "valor-agent", response: APPROVED }], async (seen) => {
        await menu._runDirect({ op: "credit_sale", label: "Credit Sale" }, menuPrep());
        assert.strictEqual(seen[0].url, "/valor/transact");
        assert.deepStrictEqual(seen[0].body.payload, TCP_PREP.payload);
    });
    const rec = reached("/pos_valor/menu/local_record");
    assert.strictEqual(rec.length, 1);
    assert.deepStrictEqual(rec[0].params, { terminal_id: "7", op: "credit_sale", req_txn_id: "R1", response: APPROVED });
    assert.strictEqual(menu.state.result.ok, true);
    const lines = menu.state.result.lines.join("\n");
    for (const want of ["Status: APPROVED", "AMEX 3703", "Approval: 801046", "Amount: 12.50", "Tran No: 12"]) {
        assert.ok(lines.includes(want), `missing "${want}" in:\n${lines}`);
    }
    assert.strictEqual(menu.state.direct, true, "Cancel must stay hidden while the terminal owns the op");
});

t("M2", "agent not running -> audit row filed as no money moved", async () => {
    const menu = freshMenu();
    await menu._runDirect({ op: "credit_sale", label: "Credit Sale" }, menuPrep());
    const fail = reached("/pos_valor/local/fail");
    assert.strictEqual(fail.length, 1);
    assert.strictEqual(fail[0].params.req_txn_id, "R1");
    assert.strictEqual(fail[0].params.reached_terminal, false);
    assert.strictEqual(menu.state.result.ok, false);
    assert.match(menu.state.result.lines[0], /Could not reach the Valor bridge agent/);
    assert.strictEqual(reached("/pos_valor/menu/local_record").length, 0);
});

t("M3", "terminal refused the connection -> no money moved, cashier sees the agent's reason", async () => {
    const menu = freshMenu();
    const error = "Could not connect to the terminal at 192.168.1.50:5000: the connection was refused.";
    await withAgent(() => [200, { ok: false, error }], async () => {
        await menu._runDirect({ op: "void", label: "Void" }, menuPrep());
    });
    assert.strictEqual(reached("/pos_valor/local/fail")[0].params.reached_terminal, false);
    assert.deepStrictEqual(menu.state.result.lines, [error]);
});

t("M4", "CRITICAL: terminal acknowledged then went quiet -> filed as outcome unknown", async () => {
    const menu = freshMenu();
    await withAgent(() => [200, { ok: false,
        error: "Terminal acknowledged the request then closed the connection without sending a transaction response." }],
    async () => {
        await menu._runDirect({ op: "credit_refund", label: "Credit Refund" }, menuPrep());
    });
    assert.strictEqual(reached("/pos_valor/local/fail")[0].params.reached_terminal, true);
    assert.strictEqual(menu.state.result.ok, false);
});

t("M5", "housekeeping op has no audit row, so a failure files nothing", async () => {
    const menu = freshMenu();
    await withAgent(() => [200, { ok: false, error: "Terminal did not respond within 185s" }], async () => {
        await menu._runDirect({ op: "settlement", label: "Settle Batch" },
                              menuPrep({ req_txn_id: false, payload: { TRAN_MODE: "0", TRAN_CODE: "9" } }));
    });
    assert.strictEqual(reached("/pos_valor/local/fail").length, 0);
    assert.strictEqual(menu.state.result.ok, false);
});

t("M6", "Reprint relays bare_result_ok to the agent", async () => {
    const menu = freshMenu(async () => ({ success: true, state: "approved", message: "", normalized: {}, response: { STATE: "0" } }));
    await withAgent(() => [200, { ok: true, service: "valor-agent", response: { STATE: "0" } }], async (seen) => {
        await menu._runDirect({ op: "reprint", label: "Reprint Receipt" },
                              menuPrep({ req_txn_id: false, bare_result_ok: true, payload: { TRAN_MODE: "0", TRAN_CODE: "11" } }));
        assert.strictEqual(seen[0].body.bare_result_ok, true);
    });
    assert.strictEqual(menu.state.result.ok, true);
    assert.strictEqual(reached("/pos_valor/menu/local_record")[0].params.req_txn_id, false);
});

t("M7", "settlement result shows batch and count", async () => {
    const response = { STATE: "0", AMOUNT: "10000", BATCH_NO: "1", TOTAL_TRAN_COUNT: "3" };
    const menu = freshMenu(async () => ({ success: true, state: "approved", message: "",
        normalized: { amount: 100, batch_no: "1" }, response }));
    await withAgent(() => [200, { ok: true, service: "valor-agent", response }], async () => {
        await menu._runDirect({ op: "settlement", label: "Settle Batch" }, menuPrep({ req_txn_id: false }));
    });
    const lines = menu.state.result.lines.join("\n");
    assert.ok(lines.includes("Batch: 1") && lines.includes("Transactions: 3") && lines.includes("Amount: 100.00"), lines);
});

t("M8", "gift / EBT balance is shown in dollars", async () => {
    const response = { STATE: "0", GIFT_BAL_AMOUNT: "65000" };
    const menu = freshMenu(async () => ({ success: true, state: "approved", message: "", normalized: {}, response }));
    await withAgent(() => [200, { ok: true, service: "valor-agent", response }], async () => {
        await menu._runDirect({ op: "gift_balance", label: "Balance" }, menuPrep());
    });
    assert.ok(menu.state.result.lines.includes("GIFT BAL AMOUNT: 650.00"), menu.state.result.lines.join("|"));
});

t("M9", "decline and terminal error are shown as failures with the reason", async () => {
    for (const [state, message] of [["declined", "Do not honor"], ["error", "Transaction Timeout/Cancelled"]]) {
        const menu = freshMenu(async () => ({ success: true, state, message, normalized: {}, response: {} }));
        await withAgent(() => [200, { ok: true, service: "valor-agent", response: { STATE: "-1" } }], async () => {
            await menu._runDirect({ op: "credit_sale", label: "Credit Sale" }, menuPrep());
        });
        assert.strictEqual(menu.state.result.ok, false);
        assert.strictEqual(menu.state.result.lines[0], `Status: ${state.toUpperCase()} — ${message}`);
    }
});

t("M10", "device reply Odoo could not record is not shown as success", async () => {
    const menu = freshMenu(async () => ({ success: false, error: "Invalid terminal response" }));
    await withAgent(() => [200, { ok: true, service: "valor-agent", response: APPROVED }], async () => {
        await menu._runDirect({ op: "credit_sale", label: "Credit Sale" }, menuPrep());
    });
    assert.strictEqual(menu.state.result.ok, false);
    assert.deepStrictEqual(menu.state.result.lines, ["Invalid terminal response"]);
});

t("M11", "Device Status asks the agent's /valor/tcp/check with the terminal address", async () => {
    const menu = freshMenu();
    await withAgent(() => [200, { ok: true, reachable: true, ms: 7,
                                  message: "The terminal at 192.168.1.50:5000 accepted a connection from this PC." }],
    async (seen) => {
        await menu._runDirect({ op: "device_status", label: "Device Status" }, menuPrep({ check: true }));
        assert.strictEqual(seen[0].url, "/valor/tcp/check");
        assert.deepStrictEqual(seen[0].body, { ip: "192.168.1.50", port: 5000 });
    });
    assert.strictEqual(menu.state.result.ok, true);
    assert.ok(menu.state.result.lines[1].includes("(7 ms)"));
    assert.strictEqual(rpcCalls.length, 0, "a reachability check must not touch Odoo");
});

t("M12", "Device Status: unreachable terminal shows the agent's reason", async () => {
    const menu = freshMenu();
    const error = "Could not connect to the terminal at 192.168.1.50:5000: no answer within 10s.";
    await withAgent(() => [200, { ok: false, reachable: false, error }], async () => {
        await menu._runDirect({ op: "device_status", label: "Device Status" }, menuPrep({ check: true }));
    });
    assert.strictEqual(menu.state.result.ok, false);
    assert.strictEqual(menu.state.result.lines[0], error);
});

t("M13", "Device Status against valor-agent 1.7.0 says to update it", async () => {
    const menu = freshMenu();
    await withAgent(() => [404, { ok: false, error: "Not found", service: "valor-agent", version: "1.7.0" }], async () => {
        await menu._runDirect({ op: "device_status", label: "Device Status" }, menuPrep({ check: true }));
    });
    assert.match(menu.state.result.lines[0], /too old .* 1\.8\.0/);
});

t("M14", "Device Status against the cash-drawer agent is not reported as a terminal fault", async () => {
    const menu = freshMenu();
    await withAgent(() => [200, { success: false, message: "unknown route" }], async () => {
        await menu._runDirect({ op: "device_status", label: "Device Status" }, menuPrep({ check: true }));
    });
    assert.match(menu.state.result.lines[0], /Something other than the Valor agent/);
});

t("M15", "Device Status with no agent running", async () => {
    const menu = freshMenu();
    await menu._runDirect({ op: "device_status", label: "Device Status" }, menuPrep({ check: true }));
    assert.match(menu.state.result.lines[0], /Could not reach the Valor bridge agent/);
});

t("M16", "Cancel pressed before the payload left: nothing is sent, row filed as no money moved", async () => {
    const menu = freshMenu();
    menu._cancelRequested = true;          // pressed while /pos_valor/menu/run answered
    menu.state.result = { ok: false, title: "Cancelled", lines: ["Operation cancelled."] };
    await withAgent(() => [200, { ok: true, service: "valor-agent", response: APPROVED }], async (seen) => {
        await menu._runDirect({ op: "credit_sale", label: "Credit Sale" }, menuPrep());
        assert.strictEqual(seen.length, 0, "the payload reached the agent after the cashier cancelled");
    });
    const fail = reached("/pos_valor/local/fail");
    assert.strictEqual(fail.length, 1);
    assert.strictEqual(fail[0].params.reached_terminal, false);
    assert.strictEqual(menu.state.result.title, "Cancelled", "the cancel notice must stay on screen");
});

t("M17", "terminal answered but Odoo was unreachable -> filed as outcome unknown", async () => {
    const menu = freshMenu(async (route) => {
        if (route === "/pos_valor/menu/local_record") {
            throw new Error("Connection lost");
        }
        return { success: true };
    });
    await withAgent(() => [200, { ok: true, service: "valor-agent", response: APPROVED }], async () => {
        await menu._runDirect({ op: "credit_sale", label: "Credit Sale" }, menuPrep());
    });
    const fail = reached("/pos_valor/local/fail");
    assert.strictEqual(fail.length, 1);
    assert.strictEqual(fail[0].params.reached_terminal, true, "the card may have been charged");
    assert.strictEqual(menu.state.result.ok, false);
    assert.match(menu.state.result.lines[0], /Could not record/);
});

let pass = 0, fail = 0;
for (const { id, desc, fn } of cases) {
    try { await fn(); console.log(`  PASS  ${id}  ${desc}`); pass++; }
    catch (e) { console.log(`  FAIL  ${id}  ${desc}\n        ${e.message}`); fail++; }
}
console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
