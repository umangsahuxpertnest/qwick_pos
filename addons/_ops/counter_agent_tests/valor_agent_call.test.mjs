// Tests the Valor POS -> bridge-agent HTTP leg against REAL servers, with the
// focus on the reported bug: what the cashier is told when the cash-drawer
// agent has taken the Valor agent's port.
import http from "node:http";
import assert from "node:assert";
import fs from "node:fs";

import path from "node:path";
import { fileURLToPath } from "node:url";
const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const SRC = path.join(REPO, "pos_valor_paytech/static/src/js/valor_payment.js");
const raw = fs.readFileSync(SRC, "utf8");

// Pull out just the helper and the _callAgent method body under test.
const helper = raw.slice(raw.indexOf("function _identifyForeignAgent"),
                         raw.indexOf("const TRAN_MODE_BY_NAME"));
const callAgentSrc = raw.slice(raw.indexOf("    async _callAgent(prep, timeoutSec) {"),
                               raw.indexOf("    // ---------- internal helpers ----------"));
assert.ok(helper.includes("cash-drawer-agent"), "helper not extracted");
assert.ok(callAgentSrc.includes("_identifyForeignAgent"), "_callAgent not extracted");

const stubs = `const _t = (s, ...a) => { let i = 0; return String(s).replace(/%s/g, () => String(a[i++])); };\n`;
const mod = await import("data:text/javascript," + encodeURIComponent(
    stubs + helper + "\nclass T {\n" + callAgentSrc + "\n}\nexport {T, _identifyForeignAgent};"));

function serve(port, handler) {
    return new Promise((r) => { const s = http.createServer(handler); s.listen(port, "127.0.0.1", () => r(s)); });
}
const json = (res, status, obj) => {
    const b = JSON.stringify(obj);
    res.writeHead(status, { "Content-Type": "application/json", "Content-Length": b.length });
    res.end(b);
};
async function withServer(port, handler, fn) {
    const s = await serve(port, handler);
    try { return await fn(); } finally { await new Promise((r) => s.close(r)); }
}

const PREP = { mode: "usb", agent_url: "http://127.0.0.1:18099", serial_port: null, baud: 9600, payload: { TRAN_MODE: "1", TRAN_CODE: "1", AMOUNT: "5.00" } };
const call = () => new mod.T()._callAgent(PREP, 5);

const cases = [];
const t = (id, desc, fn) => cases.push({ id, desc, fn });

t("V1", "healthy valor-agent: an approved sale comes straight back", async () => {
    await withServer(18099, (req, res) => json(res, 200, {
        ok: true, response: { TRAN_TYPE: "SALE", CODE: "000", AUTH_RSP_TEXT: "APPROVED", AMOUNT: "5.00" }, port_used: "COM3",
    }), async () => {
        const r = await call();
        assert.strictEqual(r.ok, true);
        assert.strictEqual(r.response.AUTH_RSP_TEXT, "APPROVED");
    });
});

t("V2", "THE REPORTED BUG: old drawer agent squats the port (HTTP 200 'unknown route')", async () => {
    await withServer(18099, (req, res) => json(res, 200, { success: false, message: "unknown route" }), async () => {
        await assert.rejects(call(), (e) => {
            // The old code returned this body verbatim, and the caller then
            // showed "Terminal error: no response".
            assert.match(e.message, /CASH-DRAWER agent is using this port/);
            assert.match(e.message, /8091|1\.7\.0/, "must say how to fix it");
            return true;
        });
    });
});

t("V3", "new drawer agent squats the port (HTTP 404, identifies itself)", async () => {
    await withServer(18099, (req, res) => json(res, 404, {
        success: false, ok: false, error: "Not found", service: "cash-drawer-agent", version: "2.0.0",
    }), async () => {
        await assert.rejects(call(), (e) => {
            assert.match(e.message, /CASH-DRAWER agent is using this port/);
            return true;
        });
    });
});

t("V4", "unrelated program answering 200 to everything is not mistaken for the agent", async () => {
    await withServer(18099, (req, res) => json(res, 200, { status: "fine" }), async () => {
        await assert.rejects(call(), (e) => {
            assert.match(e.message, /another program answered on the Valor agent's port/);
            return true;
        });
    });
});

t("V5", "unknown 404 responder is reported as a port problem, not a terminal fault", async () => {
    await withServer(18099, (req, res) => json(res, 404, { detail: "nope" }), async () => {
        await assert.rejects(call(), (e) => {
            assert.match(e.message, /not the Valor agent \(it answered 404\)/);
            return true;
        });
    });
});

t("V6", "non-JSON reply is reported with what was actually received", async () => {
    await withServer(18099, (req, res) => {
        res.writeHead(200, { "Content-Type": "text/html" });
        res.end("<html>router login page</html>");
    }, async () => {
        await assert.rejects(call(), (e) => {
            assert.match(e.message, /router login page|not JSON|another program/);
            return true;
        });
    });
});

t("V7", "a genuine agent error (terminal unplugged) still reaches the cashier unchanged", async () => {
    await withServer(18099, (req, res) => json(res, 200, {
        ok: false, error: "No serial ports found. Is the terminal connected by USB?",
    }), async () => {
        const r = await call();
        assert.strictEqual(r.ok, false, "must NOT be swallowed as a port collision");
        assert.match(r.error, /No serial ports found/);
    });
});

t("V8", "nothing listening -> a network error, not a misleading port diagnosis", async () => {
    await assert.rejects(call(), (e) => {
        assert.ok(!/CASH-DRAWER/.test(e.message), "must not blame the drawer agent when nothing is there");
        return true;
    });
});

t("V9", "the agent's POST body carries the auto-detect port and the device payload", async () => {
    let seen = null;
    await withServer(18099, (req, res) => {
        let b = ""; req.on("data", (c) => (b += c));
        req.on("end", () => { seen = JSON.parse(b); json(res, 200, { ok: true, response: { CODE: "000" } }); });
    }, async () => {
        await call();
        assert.strictEqual(seen.port, null, "blank serial port must mean auto-detect");
        assert.strictEqual(seen.baud, 9600);
        assert.strictEqual(seen.payload.AMOUNT, "5.00");
    });
});

// --- direct-mode failure classification ----------------------------------
// _publish_direct logs the row 'sent' before the browser speaks to the agent.
// When an attempt dies, the audit row must be closed out -- and the ONE thing
// that must never be got wrong is whether the card may already be charged.
const classifySrc = raw.slice(raw.indexOf("    _mayHaveReachedTerminal(agentError) {"),
                              raw.indexOf("    /**\n     * Close out the audit row"));
assert.ok(classifySrc.includes("neverSent"), "_mayHaveReachedTerminal not extracted");
const clsMod = await import("data:text/javascript," + encodeURIComponent(
    stubs + "class C {\n" + classifySrc + "\n}\nexport {C};"));
const mayHaveCharged = (msg) => new clsMod.C()._mayHaveReachedTerminal(msg);

t("F1", "agent could not find the terminal -> no money moved", async () => {
    for (const msg of [
        "No serial ports found. Is the terminal connected by USB?",
        "Could not identify the terminal among the serial ports (COM1).",
        "Multiple candidate terminal ports found (COM3, COM4).",
        "pyserial is not installed on this agent",
        "Cannot open printer 'X'",
    ]) {
        assert.strictEqual(mayHaveCharged(msg), false, msg);
    }
});

t("F2", "CRITICAL: terminal acknowledged then went quiet -> outcome UNKNOWN, not a clean failure", async () => {
    // The card may have been charged. Filing this as 'error' would hide a real
    // payment from end-of-day reconciliation.
    assert.strictEqual(mayHaveCharged(
        "Terminal acknowledged the request but sent no transaction response " +
        "within 185s. The sale may have been left unfinished on the terminal"),
        true);
});

t("F3", "a plain timeout is treated as possibly charged", async () => {
    assert.strictEqual(mayHaveCharged(
        "Terminal did not send a complete response within 185s"), true);
});

t("F4", "an unrecognised error defaults to possibly charged", async () => {
    // Pessimistic by design: an unknown failure must not be filed as 'no money
    // moved' on a guess.
    assert.strictEqual(mayHaveCharged("something nobody anticipated"), true);
    assert.strictEqual(mayHaveCharged(""), true);
    assert.strictEqual(mayHaveCharged(null), true);
});

t("F5", "a refused overlapping transaction never reached the terminal", async () => {
    assert.strictEqual(mayHaveCharged(
        "A card payment is already running on this terminal."), false);
});

let pass = 0, fail = 0;
for (const { id, desc, fn } of cases) {
    try { await fn(); console.log(`  PASS  ${id}  ${desc}`); pass++; }
    catch (e) { console.log(`  FAIL  ${id}  ${desc}\n        ${e.message}`); fail++; }
}
console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
