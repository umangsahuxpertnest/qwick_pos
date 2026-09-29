# Valor local bridge agent (and cash drawer)

A tiny HTTP bridge that lets the cloud-hosted Odoo POS drive the hardware that
is physically at the counter. It runs on the **counter PC** — not on the Odoo
server — and does two jobs:

```
                                          ┌─ TCP ────►  terminal on LAN :5000
POS browser ─HTTP─► valor-agent (:8090) ─┼─ USB ────►  terminal on COM/ttyUSB
                                          └─ spooler ─►  receipt printer ──► cash drawer
```

- **USB (serial)** — the terminal is connected by a **USB cable** and appears
  as a COM port. **No IP to configure** — the port is auto-detected. This is
  the recommended setup for VP Android terminals.
- **TCP** — the terminal is on the store LAN and you enter its IP + port 5000.

The cash drawer is opened *through the receipt printer*: it is a solenoid on
the printer's RJ11/RJ12 port, fired by an ESC/POS kick. That drawer-to-printer
cable is required — nothing in software can replace it.

## One agent, not two (v1.7.0)

Since **1.7.0** this agent also serves `GET /open`, the cash-drawer endpoint
that used to need a second program (`drawer-agent.ps1` from
`em_pos_open_cash_drawer`).

That second program defaulted to **the same port, 8090**. Both auto-start at
login, only one process can own a port, so whichever started first won and the
other died — silently, because the drawer agent is launched hidden. A till
therefore had a working drawer **or** a working card terminal, never both, and
stopping the cash drawer was what made Valor USB start working.

| Layout | Port 8090 | Port 8091 | When |
|--------|-----------|-----------|------|
| **Unified (recommended)** | `valor-agent` — card **and** drawer | — | Any till with a Valor terminal |
| Split | `valor-agent` — card only (`--no-drawer`) | `drawer-agent.ps1` | Only if you deliberately want two programs |
| Drawer only | — | `drawer-agent.ps1` | A till with no card terminal |

The POS tries `:8090/open` then `:8091/open`, so all three work without telling
Odoo which a till has. `Install-Startup.bat` disables the old
`CashDrawerAgent` startup entry for you.

If the port is taken, the agent no longer dies on "address already in use": it
probes the squatter and names it — another copy of itself, the PowerShell
drawer agent (identified by its `Microsoft-HTTPAPI` Server header), or
something unrelated — and tells the operator what to do. It never probes
`/open` while doing so, because a diagnostic must not pop the cash tray open.

## Why it's needed

With Odoo in the cloud:

- the Odoo **server** can't route to the terminal's private LAN IP, nor open
  the counter PC's USB serial port;
- the **browser** can't open raw TCP sockets or serial ports, and can't open an
  insecure connection to the terminal from an HTTPS page (mixed-content block).

So a small local agent bridges the two. Same idea as the Open Cash Drawer agent.

## Run it (Python)

Requires Python 3.7+. The TCP transport is standard-library only; the **USB
transport needs `pyserial`**:

```bash
pip install -r requirements.txt       # pyserial (only needed for USB terminals)
python valor_agent.py                 # listens on 127.0.0.1:8090
python valor_agent.py --port 8092     # custom port
python valor_agent.py --list-printers # what the drawer kick would go to
python valor_agent.py --no-drawer     # card terminal only (split layout)
```

Cash-drawer flags (Windows only — the drawer is fired through the Windows print
spooler, so `/open` returns a clear error elsewhere):

```bash
python valor_agent.py --printer "TM-T88"   # pin the printer; partial name is fine
python valor_agent.py --drawer-pin 5       # drawer wired to pin 5, not pin 2
```

The startup line reports whether USB is available (`USB serial ready` vs
`USB serial DISABLED`). `GET /valor/ping` also returns `"serial": true|false`.

## Package as a Windows .exe

> **The `.exe` in `dist/` and any `valor-agent-*-windows.zip` are build
> artifacts, not source.** Editing `valor_agent.py` changes nothing at a store
> until the binary is rebuilt and redeployed. PyInstaller does not
> cross-compile, so this must be run **on Windows**.

Double-click **`build-windows.bat`**. It installs the build dependencies,
compiles, sanity-checks the result, and writes
`valor-agent-<VERSION>-windows.zip` with the version read out of
`valor_agent.py`, so a zip can never be labelled with a version the binary does
not contain.

By hand:

```bash
pip install pyserial pyinstaller
pyinstaller --onefile --clean --name valor-agent valor_agent.py
# -> dist/valor-agent.exe
```

(Installing `pyserial` **before** running PyInstaller is what bundles USB
support into the `.exe`. Without it the exe runs but every USB transaction
fails with "pyserial is not installed".)

## Set up a USB terminal (no IP needed)

1. In the **Valor Portal** → Device Management → your device → **Edit
   Parameters** → **Terminal & Transaction** → **Valor Connect**: set
   **Connection Type** on and **Connection Mode = USB**, then **Save**.
   (Requires app version **3.0.44+ / 1.0.36RT+**.)
2. Install the **Valor USB driver** on the counter PC (`DriverInstall.exe` from
   the driver zip). On Linux, add the user to the `dialout` group.
3. Connect the terminal by USB and run a **Parameter Download**; wait for the
   **USB Listening** screen (or Settings → **Start USB** on the device).
4. In Odoo → Point of Sale → Valor Paytech → **Terminals**, set:
   - **Connection Mode** = `USB (Direct Serial)`
   - **Serial Port** = *leave blank to auto-detect* (or pin e.g. `COM3` /
     `/dev/ttyUSB0` if several serial devices are attached)
   - **Baud Rate** = `9600`
   - **Agent URL** = `http://localhost:8090`

To see which ports the agent can find, open
`http://localhost:8090/valor/usb/ports` in a browser on the counter PC.

Copy `valor-agent.exe` to each counter PC and start it at login (Startup
folder, or a Scheduled Task set to "At log on"). It must be running whenever
the cashier takes a local-mode Valor payment.

## Set up a TCP (LAN) terminal instead

Source: Valor "POS SEMI Integration → For TCP"
(valorapi.readme.io/reference/pos-semi-integration). TCP needs a terminal on
**Ethernet or Wi-Fi**, on the **same network** as the counter PC. Supported on
VL100 / VL100 Pro / VL110 / VL300 / VL500 / VL550 / VP350 / VP550 / VP800;
not on VP300 / VP300 Pro / RCKT.

1. Valor portal → **Device Management → EPI → Edit Parameter → Terminal &
   Transaction → Valor Connect** → enable **Connection Type** → select
   **TCP** → Save.
2. On the terminal, run a **Param Download**. It then shows its **IP address**
   and *"Server is Waiting for Transaction"* — it is listening on **port 5000**.
3. Give the terminal a fixed address (DHCP reservation in the router). If the
   router hands it a new IP, every payment fails until Odoo is updated.
4. In Odoo → Point of Sale → Valor Paytech → **Terminals**, open the terminal
   and set:
   - **Connection Mode** = `TCP (Local Network)`
   - **Local IP** = the IP shown on the terminal screen (just the IP — no
     `http://`, no `:5000`; Odoo rejects those)
   - **Local Port** = `5000`
   - **Agent URL** = `http://localhost:8090` (match the agent's `--port`)
5. On the counter PC, open
   `http://localhost:8090/valor/tcp/check?ip=<terminal IP>&port=5000`.
   `"reachable": true` means this PC can reach the terminal. The check opens a
   connection and closes it without sending anything, so nothing starts on the
   terminal. **Check Status** on the terminal form in Odoo shows this link.

What TCP mode does differently from USB, on the agent side:

- **One transaction per terminal.** A second payment to a terminal that is
  still waiting for a card is refused ("A card payment is already running on
  this terminal") instead of sending the terminal a second payload.
- **"Never sent" and "maybe charged" are told apart.** If the agent cannot
  connect (refused, timed out, wrong IP, different network) it says
  "Could not connect to the terminal at …", and Odoo files the attempt as
  *Error* (no money moved). Anything that fails *after* the payload went out
  is filed as *Timeout* (outcome unknown: check the terminal).
- **The POS "Valor Terminal" menu works over TCP.** Void, refund, pre-auth,
  ticket, tip adjust, EBT/gift ops, settlement, reports, reprint and
  downloads go through the agent. A cloud terminal's menu is unchanged.
  Device Status runs the TCP check above.

Cancelling is still done on the terminal keypad: Valor documents no remote
cancel for TCP.

## HTTP API

| Method | Path                | Body                                                | Returns |
|--------|---------------------|-----------------------------------------------------|---------|
| GET    | `/valor/ping`       | —                                                   | `{"ok": true, "serial": true\|false, ...}` |
| GET    | `/valor/usb/ports`  | —                                                   | `{"ok": true, "ports": [...]}` |
| POST   | `/valor/transact`   | `{"ip","port","payload":{...},"timeout":185}` (+ `"bare_result_ok": true` for Reprint only) | `{"ok": true, "response": {...}}` |
| GET/POST | `/valor/tcp/check` | `?ip=…&port=5000` or `{"ip","port"}`              | `{"ok": true, "reachable": true, "ms": 12}` — sends nothing to the terminal |
| POST   | `/valor/usb/transact` | `{"port"\|null,"baud":9600,"payload":{...},"timeout":185}` | `{"ok": true, "response": {...}, "port_used":"COM3"}` |
| GET/POST | `/open`, `/drawer/open` | —                                                 | `{"success": true, "ok": true, "printer": "...", "pin": 2}` |
| GET    | `/drawer/printers`  | —                                                   | every printer, the Windows default, and the one `/open` would use |
| GET    | `/ping`             | —                                                   | same as `/valor/ping` |

Any unknown path returns **HTTP 404** carrying `"service": "valor-agent"`, so a
caller can tell "wrong program on this port" from "the request failed". The
drawer reply carries **both** `success` (what the POS drawer code reads) and
`ok` (what the Valor code reads), which is what makes `/open` a drop-in
replacement for the agent it supersedes.

`payload` is the bare device JSON (`TRAN_MODE`/`TRAN_CODE`/`AMOUNT`/tags/
`lineItems`). `response` is the terminal's device JSON, which Odoo normalizes
and audit-logs exactly like a cloud transaction. For USB, `port: null` (or
omitted / `"auto"`) auto-detects the COM port.

## Notes / limits

- **One synchronous round-trip** in both transports. The agent holds the
  connection open until the terminal replies (up to ~180s) — there's no
  polling. Cancelling is done on the terminal keypad; there is no cloud-style
  remote cancel in direct mode.
- **USB framing:** `<STX>{json}<ETX>` (0x02 … 0x03) at **9600** baud, 8N1. The
  agent skips the device's per-payload ACK (0x06) and returns the JSON frame.
- **USB permissions (Linux):** the agent user must be in the `dialout` group to
  open `/dev/ttyUSB*`.
- Binds to `127.0.0.1` **and `[::1]`** by default, so only the local browser can
  reach it and `localhost` works whichever stack Windows resolves it to. (On
  Windows `localhost` usually resolves to `::1` first; an IPv4-only agent is
  reachable at `127.0.0.1` but not at the address every guide tells people to
  type.) If IPv6 is off, it logs a note and carries on with IPv4.
- **Refuses to share its port.** `http.server` sets `SO_REUSEADDR`, which on
  Windows lets a *second* process bind the same listening port, with delivery
  between the two left undefined — two agents would both seem to start and
  payments would land arbitrarily. The agent uses `SO_EXCLUSIVEADDRUSE` instead,
  so the second copy fails cleanly and says who has the port.
- CORS is permissive (`*`) so the HTTPS Odoo page can call `localhost`.
- **One card transaction at a time.** The HTTP server is threaded but there is
  one cable, so a second `/valor/usb/transact` while one is in flight is
  *refused*, not queued — queuing would fire the second payment the moment the
  first finished, with nobody watching. The drawer has its own lock.
- **The cash drawer is opened through the printer.** The drawer is a solenoid
  on the printer's RJ11/RJ12 port; the agent sends `ESC p m 25 250` to the
  print queue. If that drawer-to-printer cable is missing the agent still
  reports success, because the printer accepted the bytes — it cannot tell.
- Auto-detection **refuses** PDF / XPS / OneNote / fax pseudo-printers: picking
  one would report success while the kick vanished into a save dialog.

## Tests

```bash
bash ../../_ops/counter_agent_tests/run.sh
```

100 tests. python3 + node 18, no Odoo and no hardware. Covers routing,
ack/response classification, framing (including an unframed reply), printer
selection, the single-flight lock, line-noise byte offsets, port exclusivity,
the port-squatter diagnosis, and the POS-side probing on both agents.
