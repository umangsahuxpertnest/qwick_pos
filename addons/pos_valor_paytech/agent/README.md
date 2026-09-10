# Valor local bridge agent

A tiny HTTP bridge that lets the cloud-hosted Odoo POS talk to a Valor terminal
that is physically at the counter. It runs on the **counter PC**, next to the
terminal — not on the Odoo server — and supports two transports:

```
                                          ┌─ TCP ─►  terminal on LAN :5000
POS browser ─HTTP─► valor-agent (:8090) ─┤
                                          └─ USB ─►  terminal on COM/ttyUSB
```

- **USB (serial)** — the terminal is connected by a **USB cable** and appears
  as a COM port. **No IP to configure** — the port is auto-detected. This is
  the recommended setup for VP Android terminals.
- **TCP** — the terminal is on the store LAN and you enter its IP + port 5000.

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
pip install -r requirements.txt     # pyserial (only needed for USB terminals)
python valor_agent.py               # listens on 127.0.0.1:8090
python valor_agent.py --port 8090   # custom port
```

The startup line reports whether USB is available (`USB serial ready` vs
`USB serial DISABLED`). `GET /valor/ping` also returns `"serial": true|false`.

## Package as a Windows .exe

```bash
pip install pyserial pyinstaller
pyinstaller --onefile --name valor-agent valor_agent.py
# -> dist/valor-agent.exe
```

(Installing `pyserial` **before** running PyInstaller is what bundles USB
support into the `.exe`.)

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

1. In VALOR TMS, enable the **POS Integration** flag for the EPI and download
   parameters on the device.
2. Reboot. The terminal shows its **IP address** and
   *"Server is Waiting for Transaction"* — it's now listening on **port 5000**.
3. In Odoo → Point of Sale → Valor Paytech → **Terminals**, open the terminal
   and set:
   - **Connection Mode** = `Local (Direct TCP)`
   - **Local IP** = the IP shown on the terminal screen
   - **Local Port** = `5000`
   - **Agent URL** = `http://localhost:8090` (match the agent's `--port`)

## HTTP API

| Method | Path                | Body                                                | Returns |
|--------|---------------------|-----------------------------------------------------|---------|
| GET    | `/valor/ping`       | —                                                   | `{"ok": true, "serial": true\|false, ...}` |
| GET    | `/valor/usb/ports`  | —                                                   | `{"ok": true, "ports": [...]}` |
| POST   | `/valor/transact`   | `{"ip","port","payload":{...},"timeout":185}`       | `{"ok": true, "response": {...}}` |
| POST   | `/valor/usb/transact` | `{"port"\|null,"baud":9600,"payload":{...},"timeout":185}` | `{"ok": true, "response": {...}, "port_used":"COM3"}` |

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
- Binds to `127.0.0.1` by default so only the local browser can reach it.
- CORS is permissive (`*`) so the HTTPS Odoo page can call `localhost`.
