// End-to-end test of the POS cash-drawer probe against REAL HTTP servers on
// loopback -- the same code path the browser takes, with real fetch, real
// status codes and real JSON bodies.
import http from "node:http";
import assert from "node:assert";
import fs from "node:fs";

import path from "node:path";
import { fileURLToPath } from "node:url";
const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const SRC = path.join(REPO, "em_pos_open_cash_drawer/static/src/js/pos.js");

// Load the module body with the Odoo imports stripped and stubs injected.
const raw = fs.readFileSync(SRC, "utf8");
const body = raw
    .replace(/^\/\*\* @odoo-module \*\/$/m, "")
    .replace(/^import .*$/gm, "");
const stubs = `
const _t = (s, ...a) => { let i = 0; return String(s).replace(/%s|%o/g, () => String(a[i++])); };
let PATCHED = null;
const patch = (proto, defs) => { PATCHED = defs; };
const PosStore = { prototype: {} };
`;

// The payment-screen patch is a separate file; load it the same way.
const PS_SRC = path.join(REPO, "em_pos_open_cash_drawer/static/src/js/payment_screen.js");
const psBody = fs.readFileSync(PS_SRC, "utf8")
    .replace(/^\/\*\* @odoo-module \*\/$/m, "")
    .replace(/^import .*$/gm, "");
const psStubs = `
let PS = null;
const patch = (proto, defs) => { PS = defs; };
const PaymentScreen = { prototype: {} };
`;
const psMod = await import(
    "data:text/javascript," + encodeURIComponent(psStubs + psBody + "\nexport {PS};"));
const mod = await import(
    "data:text/javascript," + encodeURIComponent(stubs + body + "\nexport {PATCHED, defaultAgentUrls, pulseCashDrawer};")
);

// --- test doubles for the agents -----------------------------------------
function serve(port, handler) {
    return new Promise((resolve) => {
        const s = http.createServer(handler);
        s.listen(port, "127.0.0.1", () => resolve(s));
    });
}
const json = (res, status, obj) => {
    const b = JSON.stringify(obj);
    res.writeHead(status, { "Content-Type": "application/json", "Content-Length": b.length });
    res.end(b);
};

// A working unified valor-agent 1.7.0 (drawer + card on one port).
const unifiedAgent = (name) => (req, res) => {
    const path = req.url.split("?")[0].replace(/\/$/, "");
    if (path === "/open" || path === "/drawer/open")
        return json(res, 200, { success: true, ok: true, printer: name, pin: 2 });
    if (path === "/valor/ping")
        return json(res, 200, { ok: true, service: "valor-agent", version: "1.7.0" });
    return json(res, 404, { ok: false, success: false, error: "Not found", service: "valor-agent" });
};
// drawer-agent.ps1 2.0.0 (drawer only).
const drawerAgent = (name) => (req, res) => {
    const path = req.url.split("?")[0].replace(/\/$/, "");
    if (path === "/open") return json(res, 200, { success: true, ok: true, printer: name, pin: 2 });
    if (path === "/ping") return json(res, 200, { ok: true, service: "cash-drawer-agent", version: "2.0.0" });
    return json(res, 404, { ok: false, success: false, error: "Not found", service: "cash-drawer-agent" });
};
// An agent that is running but cannot drive the drawer (printer off / no cable).
const brokenDrawer = (msg) => (req, res) => {
    const path = req.url.split("?")[0].replace(/\/$/, "");
    if (path === "/open") return json(res, 200, { success: false, ok: false, message: msg, error: msg });
    return json(res, 404, { ok: false, error: "Not found" });
};
// valor-agent 1.6.0: on 8090 but has NO drawer support at all -> 404 on /open.
const oldValorAgent = (req, res) => {
    const path = req.url.split("?")[0].replace(/\/$/, "");
    if (path === "/valor/ping") return json(res, 200, { ok: true, service: "valor-agent", version: "1.6.0" });
    return json(res, 404, { ok: false, error: "Not found" });
};
// An unrelated program that answers 200 to everything (the dangerous case).
const chattyStranger = (req, res) => json(res, 200, { status: "ok", note: "not a drawer agent" });

// The module logs failures with console.error/warn by design; that is not
// test output. Capture instead of printing.
const LOGS = [];
console.error = (...a) => LOGS.push(["error", ...a]);
console.warn = (...a) => LOGS.push(["warn", ...a]);

// --- harness --------------------------------------------------------------
const results = [];
function record(id, desc, fn) { results.push({ id, desc, fn }); }

async function withServers(specs, fn) {
    const servers = [];
    try {
        for (const [port, handler] of specs) servers.push(await serve(port, handler));
        return await fn();
    } finally {
        for (const s of servers) await new Promise((r) => s.close(r));
    }
}

// Drive the patched openCashbox exactly as the POS would.
function makeStore(configOverrides = {}) {
    const notes = [];
    const store = Object.create(mod.PATCHED);
    store.config = { cash_drawer_agent_url: "", ...configOverrides };
    store.env = { services: { notification: { add: (msg, opts) => notes.push({ msg, opts }) } } };
    store.notes = notes;
    return store;
}

record("D1", "unified valor-agent on 8090 serves /open -> drawer opens", async () => {
    await withServers([[8090, unifiedAgent("EPSON TM-T88V Receipt")]], async () => {
        const store = makeStore();
        assert.strictEqual(await store.openCashbox(), true);
        assert.match(store.notes[0].msg, /Cash drawer opened/);
    });
});

record("D2", "drawer-only till: nothing on 8090, agent on 8091 -> falls through and opens", async () => {
    await withServers([[8091, drawerAgent("POS-80")]], async () => {
        const store = makeStore();
        assert.strictEqual(await store.openCashbox(), true);
        assert.match(store.notes[0].msg, /Cash drawer opened/);
    });
});

record("D3", "old valor-agent 1.6.0 squats 8090 (404 on /open), drawer agent on 8091 -> still opens", async () => {
    await withServers([[8090, oldValorAgent], [8091, drawerAgent("EPSON TM-T88")]], async () => {
        const store = makeStore();
        assert.strictEqual(await store.openCashbox(), true, "must fall through the 404 to 8091");
        assert.match(store.notes[0].msg, /Cash drawer opened/);
    });
});

record("D4", "no agent anywhere -> 'not running' notice WITH the installer button", async () => {
    await withServers([], async () => {
        const store = makeStore();
        assert.strictEqual(await store.openCashbox(), false);
        assert.match(store.notes[0].msg, /agent not running/i);
        assert.ok(store.notes[0].opts.buttons?.length, "must offer the setup button");
    });
});

record("D5", "agent up but printer off -> printer advice, NOT the installer button", async () => {
    await withServers([[8090, brokenDrawer("the printer 'EPSON TM-T88V' refused the job; it may be offline")]], async () => {
        const store = makeStore();
        assert.strictEqual(await store.openCashbox(), false);
        const n = store.notes[0];
        assert.match(n.msg, /drawer cable is plugged into the printer/);
        assert.match(n.msg, /refused the job/);
        assert.ok(!n.opts.buttons, "must NOT tell them to reinstall an agent that is running");
    });
});

record("D6", "REGRESSION: a stranger answering 200 must never be reported as success", async () => {
    await withServers([[8090, chattyStranger], [8091, chattyStranger]], async () => {
        const store = makeStore();
        const ok = await store.openCashbox();
        assert.strictEqual(ok, false, "old code reported success here (data.success !== false)");
        assert.ok(!/Cash drawer opened/.test(store.notes.map((n) => n.msg).join(" ")));
    });
});

record("D7", "broken agent on 8090 must not stop a healthy agent on 8091 being used", async () => {
    await withServers([[8090, brokenDrawer("no printer found")], [8091, drawerAgent("Star TSP100")]], async () => {
        const store = makeStore();
        assert.strictEqual(await store.openCashbox(), true);
    });
});

record("D8", "config override with a custom port and no /open suffix is honoured", async () => {
    await withServers([[8095, drawerAgent("Bixolon SRP-350")]], async () => {
        const store = makeStore({ cash_drawer_agent_url: "http://localhost:8095" });
        assert.strictEqual(await store.openCashbox(), true);
    });
});

record("D9", "config override already ending in /open is not doubled", async () => {
    await withServers([[8095, drawerAgent("X")]], async () => {
        const store = makeStore({ cash_drawer_agent_url: "http://127.0.0.1:8095/open" });
        assert.strictEqual(await store.openCashbox(), true);
    });
});

record("D10", "non-localhost override is ignored and the defaults still work", async () => {
    await withServers([[8090, unifiedAgent("EPSON TM-T88V")]], async () => {
        const store = makeStore({ cash_drawer_agent_url: "http://192.168.1.50:8090/open" });
        assert.strictEqual(await store.openCashbox(), true, "must fall back to localhost candidates");
    });
});

record("D11", "candidate list covers both ports on both host spellings", async () => {
    const urls = mod.defaultAgentUrls();
    assert.deepStrictEqual(urls, [
        "http://localhost:8090/open", "http://127.0.0.1:8090/open",
        "http://localhost:8091/open", "http://127.0.0.1:8091/open",
    ]);
});

record("D12", "unparseable body (old agent's unescaped printer name) is not a success", async () => {
    await withServers([[8090, (req, res) => {
        // Exactly what the OLD agent emitted for a shared queue: invalid JSON.
        const b = '{"success": true, "printer": "\\\\SERVER\\EPSON TM-T88"}';
        res.writeHead(200, { "Content-Type": "application/json", "Content-Length": Buffer.byteLength(b) });
        res.end(b);
    }]], async () => {
        const store = makeStore();
        assert.strictEqual(await store.openCashbox(), false);
    });
});

// --- payment screen auto-open -------------------------------------------
// Drive the patched addNewPaymentLine with a stubbed super, so the return
// values Odoo 18 actually produces are exercised.
function makeScreen(superResult, cfg = {}) {
    const opened = [];
    // Model Odoo's patch() faithfully: it re-parents the patch object onto the
    // original prototype, which is what makes `super.x()` inside a patch
    // resolve to the core implementation. Assigning the methods onto an
    // instance instead leaves `super` pointing at Object.prototype.
    Object.setPrototypeOf(psMod.PS, {
        async addNewPaymentLine() { return superResult; },   // core Odoo 18
        // Core Odoo 18 onMounted: auto-adds the ONLY payment method.
        onMounted() {
            if (cfg.__onlyOnePaymentMethod) {
                this.addNewPaymentLine(CASH);
            }
            return "MOUNTED";
        },
    });
    const screen = Object.create(psMod.PS);
    screen.pos = {
        config: { allow_open_cash_d: true, auto_open_cash_drawer_on_cash: true, ...cfg },
        openCashbox: () => { opened.push(1); return Promise.resolve(true); },
    };
    screen.opened = opened;
    return screen;
}
const CASH = { type: "cash", is_cash_count: true };

record("P1", "cash line actually added (true) -> drawer opens", async () => {
    const s = makeScreen(true);
    await s.addNewPaymentLine(CASH);
    assert.strictEqual(s.opened.length, 1);
});

record("P2", "REGRESSION: undefined (cash-rounding bail-out, NO line added) must not open", async () => {
    const s = makeScreen(undefined);
    await s.addNewPaymentLine(CASH);
    assert.strictEqual(s.opened.length, 0, "old `added !== false` opened the drawer here");
});

record("P3", "false (electronic payment already in progress) must not open", async () => {
    const s = makeScreen(false);
    await s.addNewPaymentLine(CASH);
    assert.strictEqual(s.opened.length, 0);
});

record("P4", "a card payment method never opens the drawer", async () => {
    const s = makeScreen(true);
    await s.addNewPaymentLine({ type: "bank", is_cash_count: false });
    assert.strictEqual(s.opened.length, 0);
});

record("P5", "auto-open switched off is respected", async () => {
    const s = makeScreen(true, { auto_open_cash_drawer_on_cash: false });
    await s.addNewPaymentLine(CASH);
    assert.strictEqual(s.opened.length, 0);
});

record("P6", "feature switched off entirely is respected", async () => {
    const s = makeScreen(true, { allow_open_cash_d: false });
    await s.addNewPaymentLine(CASH);
    assert.strictEqual(s.opened.length, 0);
});

record("P8", "REGRESSION: cash-only lane -- entering the payment screen must NOT open the drawer", async () => {
    // Core auto-adds the single payment method on mount. The drawer used to
    // fly open the instant the cashier pressed Payment, before anything was
    // tendered, and again on every Back-and-return.
    const s = makeScreen(true, { __onlyOnePaymentMethod: true });
    s.onMounted();
    await new Promise((r) => setTimeout(r, 10));
    assert.strictEqual(s.opened.length, 0, "drawer opened on mount");
});

record("P9", "a real tap AFTER mount still opens the drawer", async () => {
    const s = makeScreen(true, { __onlyOnePaymentMethod: true });
    s.onMounted();
    await new Promise((r) => setTimeout(r, 10));
    await s.addNewPaymentLine(CASH);          // the cashier taps Cash
    assert.strictEqual(s.opened.length, 1);
});

record("P10", "onMounted still returns what core returns", async () => {
    assert.strictEqual(makeScreen(true).onMounted(), "MOUNTED");
});

record("P7", "the caller still gets the original return value", async () => {
    assert.strictEqual(await makeScreen(true).addNewPaymentLine(CASH), true);
    assert.strictEqual(await makeScreen(false).addNewPaymentLine(CASH), false);
    assert.strictEqual(await makeScreen(undefined).addNewPaymentLine(CASH), undefined);
});

// --- Cash In / Cash Out --------------------------------------------------
function makeCashMoveStore(cfg = {}) {
    const opened = [];
    Object.setPrototypeOf(mod.PATCHED, { cashMove() { return "DIALOG"; } });  // core
    const store = Object.create(mod.PATCHED);
    store.config = { allow_open_cash_d: true, ...cfg };
    store.openCashbox = () => { opened.push(1); return Promise.resolve(true); };
    store.opened = opened;
    return store;
}

record("C1", "Cash In/Out opens the drawer (core only pokes an IoT box that a cloud POS has not got)", async () => {
    const s = makeCashMoveStore();
    s.cashMove();
    assert.strictEqual(s.opened.length, 1);
});

record("C2", "Cash In/Out still returns the core dialog handle", async () => {
    assert.strictEqual(makeCashMoveStore().cashMove(), "DIALOG");
});

record("C3", "Cash In/Out respects the feature flag", async () => {
    const s = makeCashMoveStore({ allow_open_cash_d: false });
    s.cashMove();
    assert.strictEqual(s.opened.length, 0);
});

let pass = 0, fail = 0;
for (const { id, desc, fn } of results) {
    try { await fn(); console.log(`  PASS  ${id}  ${desc}`); pass++; }
    catch (e) { console.log(`  FAIL  ${id}  ${desc}\n        ${e.message}`); fail++; }
}
console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
