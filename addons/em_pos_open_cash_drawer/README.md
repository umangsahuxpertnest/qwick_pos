# POS Open Cash Drawer (counter agent)

Adds a one-click **"Open Cash Drawer"** button to the Odoo 18 POS product and
payment screens. Clicking it pulses the cash drawer connected to the USB
receipt printer — **no receipt, no paper feed, no cut**.

Built for a **cloud / SaaS** deployment with **multiple stores**.

## Why an agent (and not server-side USB)

Odoo runs in the cloud, so the **server has no access to a store's USB
printer**. The drawer-kick must originate at the store. A tiny **cash-drawer
agent** runs on each Windows counter PC and listens on `localhost`. The POS
(in the browser) does a `fetch()` to that local agent, which sends the ESC/POS
drawer-kick (`ESC p m t1 t2`) to the USB printer.

```
   Store A, PC-1 ─┐                                    ┌─ agent on PC-1 → PC-1 drawer
   Store A, PC-2 ─┤   browser POS (cloud Odoo, HTTPS)  ├─ agent on PC-2 → PC-2 drawer
   Store B, PC-3 ─┘   "Open Cash Drawer" → localhost   └─ agent on PC-3 → PC-3 drawer
```

Because the call goes to the counter's **own** `localhost`, each PC opens its
own drawer. There is **nothing per-store / per-account to map in Odoo** — the
machine the cashier is sitting at decides which drawer opens.

## Requirements

- The cash-drawer agent (the QwikPOS `.exe`) installed and **running on each
  Windows counter PC**, listening on `http://localhost:8080/open`.
  - The agent sends the ESC/POS drawer-kick over the USB printer driver.
  - It returns CORS headers, so the browser POS can call it even when Odoo is
    served over HTTPS (`http://localhost` is exempt from mixed-content blocking).
- The POS opened in **Chrome/Edge** on that PC.

## Install (Odoo side — once per store database)

1. Copy `em_pos_open_cash_drawer/` into the addons path (or the SaaS template
   so new tenants inherit it).
2. Install/upgrade the module on each store database.
3. **Settings → Point of Sale → Connected Devices → Open Cash Drawer**:
   - tick **Open Cash Drawer** to show the button;
   - leave **Cash Drawer Agent URL** empty (defaults to
     `http://localhost:8080/open`); set it only if the agent uses another port.

## Per counter PC (once)

Install and auto-start the cash-drawer agent. Verify it is reachable from that
PC's browser console:

```js
fetch('http://localhost:8080/open', { method: 'POST' })
  .then(r => r.text()).then(t => alert('OK ' + t))
  .catch(e => alert('FAIL ' + e));
```

## Behaviour when the agent isn't running

The button never interrupts the cashier. When the agent can't be reached it
shows a sticky notice with a **"Set up cash drawer"** button. Clicking it
downloads a tiny one-click installer (`/cash_drawer/agent/installer.bat`,
generated with this server's URL baked in) which:

- downloads the bundled agent into `%LOCALAPPDATA%\QwikPOS` (no admin needed),
- registers a **Startup** shortcut so it auto-runs on every login,
- launches it immediately.

So setup is **once per counter PC** and self-service. No firewall rule is
needed — Windows Firewall never filters loopback (`localhost`) traffic.

### Bundled agent
The 150 MB **self-contained** agent (`QwikPOS_v1_Windows7.exe`, bundles the
.NET runtime) lives at `static/agent/` and is served by Odoo's static handler.
Being self-contained it runs on **Windows 7 SP1 → 11 with no .NET install**.
It is **64-bit**; a 32-bit Windows counter would need an x86 rebuild.

### Zero-touch rollout
For no clicks at all, push the same installer (or the exe + a Startup shortcut)
through Group Policy / Intune / your RMM so every counter is set up
automatically.

## Files
- [`__manifest__.py`](__manifest__.py) — module metadata, assets.
- [`models/pos.py`](models/pos.py) — `pos.config` fields (button toggle, agent URL).
- [`static/src/js/pos.js`](static/src/js/pos.js) — `openCashbox()` patch, calls the local agent.
- [`static/src/xml/pos.xml`](static/src/xml/pos.xml) — the button on the product & payment screens.
- [`views/views.xml`](views/views.xml) — config fields in the POS settings.

## Switching drawer pin (2 vs 5)

The pin is decided by the **agent**, not Odoo (the agent sends `1B 70 00 19 FA`
for pin 2 or `1B 70 01 19 FA` for pin 5). Configure it in the agent if your
drawer is wired to pin 5.
