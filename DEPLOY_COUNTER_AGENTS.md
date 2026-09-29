# Fixing the cash drawer / Valor port clash

**The bug.** `valor-agent` (card terminal) and `drawer-agent.ps1` (cash drawer)
both listened on **port 8090**, and both auto-start at login. Only one program
can own a port, so whichever started first won and the other died — silently,
because the drawer agent is launched with `-WindowStyle Hidden`. That is why
**stopping the cash drawer made the Valor USB terminal start working.**

**The fix.** `valor-agent` 1.7.0 now opens the cash drawer itself, so a till
needs **one** program instead of two and a clash is impossible. Tills without a
Valor terminal keep the drawer agent, which has moved to **port 8091**. The POS
tries `:8090/open` then `:8091/open`, so every layout works.

**Two modules changed, plus a Windows binary that must be rebuilt.**

| Module | Version | Ship |
|---|---|---|
| `em_pos_open_cash_drawer` | `18.0.9.0.0` | whole folder |
| `pos_valor_paytech` | `18.0.1.1.0` | whole folder |

`addons/_ops/counter_agent_tests/` is developer tooling. It is not a module and
does not go to live.

> **Superseded for the Valor side by 1.8.0.** `pos_valor_paytech` `18.0.1.2.0`
> and `valor-agent` **1.8.0** add the TCP connection mode on top of everything
> below. Build and ship 1.8.0 rather than 1.7.0; TCP deploy steps and test
> cases are in `VALOR_TCP_TEST_CASES.md`.

---

## 1. What changed

### `em_pos_open_cash_drawer`

| | File | Why |
|---|---|---|
| M | `__manifest__.py` | version `18.0.9.0.0`; description no longer claims port 8080 |
| M | `static/agent/drawer-agent.ps1` | **v2.0.0** — port **8091**, `-Port`/`-Printer`/`-Pin` parameters, `/ping` + `/printers`, **404** on unknown routes, per-request `try/catch`, a log file, honest printer errors |
| M | `static/src/js/pos.js` | tries 8090 then 8091; requires `success === true`; `cashMove` now opens the drawer |
| M | `static/src/js/payment_screen.js` | `added === true` instead of `added !== false`; **no longer opens the drawer when core auto-adds the only payment method on payment-screen mount** |
| M | `controllers/main.py` | installer detects the unified agent, stops the old copy, installs to 8091, verifies it answered; template uses `.replace` not `.format` |
| M | `models/pos.py` | field help gave the wrong port |
| M | `views/views.xml` | placeholder gave the wrong port |

### `pos_valor_paytech`

| | File | Why |
|---|---|---|
| M | `__manifest__.py` | version `18.0.1.1.0` |
| M | `agent/valor_agent.py` | **v1.7.0** — serves `/open`, `/drawer/open`, `/drawer/printers`, `/ping`; names the program squatting the port; refuses to share it (`SO_EXCLUSIVEADDRUSE`); listens on IPv4 **and** `[::1]`; single-flight lock on the COM port; query strings no longer 404; TCP overall deadline; byte-exact buffer offsets; accepts an unframed serial reply; non-zero exit on failure |
| M | `controllers/valor_controller.py` | new `/pos_valor/local/fail` — closes out the audit row for a direct attempt that produced no reply, distinguishing "no money moved" from "outcome unknown" |
| M | `static/src/js/valor_payment.js` | reports those failures, so retries stop leaving phantom `sent` rows |
| **A** | `agent/build-windows.bat` | reproducible `.exe` build, version read from source |
| M | `agent/dist/Install-Startup.bat` | disables the old `CashDrawerAgent` startup entry, stops stale copies, verifies the agent answered |
| M | `agent/dist/READ-ME-FIRST.txt` | rewritten for the combined role |
| M | `static/src/js/valor_payment.js` | identifies a foreign responder instead of "Terminal error: no response" |
| M | `agent/dist/Install-Startup.bat` | passes options through and **bakes them into the startup shortcut**, so `--printer` / `--drawer-pin` survive a reboot |

---

## 2. Rebuild the Windows binary — do this FIRST

> **`dist/valor-agent.exe` is still the 1.6.0 build from 19 Aug.** Editing
> `valor_agent.py` changes nothing at a store until the `.exe` is rebuilt.
> PyInstaller does not cross-compile: this must be run **on Windows**.

```bat
cd addons\pos_valor_paytech\agent
build-windows.bat
```

Produces `dist\valor-agent.exe` and `valor-agent-1.7.0-windows.zip`. Delete the
old `valor-agent-1.6.0-windows.zip` so nobody ships a stale build.

Check the build before it leaves your desk:

```bat
dist\valor-agent.exe --list-printers
dist\valor-agent.exe
```
The second prints `[valor-agent] v1.7.0 listening on http://127.0.0.1:8090` and
a `cash drawer -> <printer>` line. Then `http://localhost:8090/valor/ping` must
show `"version": "1.7.0"` and `"drawer": true`.

---

## 3. Server side

```bash
# 1. put both module folders in place (back up what is there first)
# 2. restart Odoo, then upgrade every database
odoo -d <DB> -u em_pos_open_cash_drawer,pos_valor_paytech --no-http --stop-after-init

# 3. flush the POS asset bundles so the new JS actually loads
psql -U odoo -d <DB> -c "DELETE FROM ir_attachment WHERE url LIKE '/web/assets/%' OR name LIKE '%.assets_%';"
```

No configuration change is needed. Leave **Cash Drawer Agent URL** empty and
leave the Valor terminal's **Bridge Agent URL** at `http://localhost:8090`.

---

## 4. Per counter PC

### Tills WITH a Valor terminal — the recommended path

1. Copy the three files from `valor-agent-1.7.0-windows.zip` into
   `C:\QwikPOS\ValorAgent\`.
2. Log in as the **cashier account** and double-click **`Install-Startup.bat`**.
   It disables the old `CashDrawerAgent.lnk`, stops any running
   `drawer-agent.ps1`, stops any old `valor-agent.exe`, installs the new one,
   starts it and checks it answered.

   > ### Do NOT "Run as Administrator"
   >
   > It needs no elevation, and elevating it **breaks the install in a way you
   > will not notice until the next reboot**. The startup shortcut is written to
   > `[Environment]::GetFolderPath('Startup')` — the Startup folder of *whoever
   > ran it*. Run it elevated and the shortcut lands in the **Administrator's**
   > Startup folder, so the agent never auto-starts for the cashier. Everything
   > looks perfect on the day: the agent is running, `/valor/ping` answers, a
   > card sale works. The failure appears the next morning.
   >
   > Same for the cashier account: install it logged in as the user who actually
   > runs the till, not as a technician profile.
   >
   > (The one thing that *does* need an elevated PowerShell is
   > `netsh http add urlacl`, and only for the separate `drawer-agent.ps1` on a
   > till with no card terminal.)

3. Verify in a browser **on that PC**:
   - `http://localhost:8090/valor/ping` → `"version": "1.7.0"`, `"drawer": true`
   - `http://localhost:8090/drawer/printers` → `"selected"` is the receipt printer
4. Take a card sale, and click **Open Cash Drawer**.
5. **Reboot and re-check `/valor/ping`.** This is the step that proves
   auto-start actually works, and it is the one most often skipped.

### Doing it by hand (if the installer fails)

The installer does all of this for you. Use this only to diagnose.

```bat
:: 1. Stop the old Valor agent
taskkill /IM valor-agent.exe /F

:: 2. Stop the old cash-drawer agent.
::    netstat will NOT find it -- see the warning below.
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='powershell.exe'\" | Where-Object { $_.CommandLine -like '*drawer-agent.ps1*' } | ForEach-Object { Write-Host $_.ProcessId; Stop-Process -Id $_.ProcessId -Force }"

:: 3. Disable the old startup entry (Win+R -> shell:startup)
::    Rename rather than delete, so you can roll back:
::       CashDrawerAgent.lnk  ->  CashDrawerAgent.lnk.disabled

:: 4. Confirm 8090 is free, then install
netstat -ano | findstr :8090
```

> **`netstat` cannot identify the old drawer agent.** It uses .NET
> `HttpListener`, whose port is owned by the kernel driver **HTTP.SYS**, not by
> `powershell.exe`. `netstat -ano | findstr :8090` therefore reports **PID 4
> (System)**, and `tasklist /FI "PID eq 4"` just says `System` — a dead end that
> looks like a Windows problem. Use the `Win32_Process` command-line query above
> instead, or `netsh http show servicestate` to list HTTP.SYS registrations.
>
> `valor-agent` is plain Python sockets, so `netstat` *does* name it correctly.

> **After the fix, two LISTENING rows on 8090 is CORRECT.** v1.7.0 listens on
> both `127.0.0.1` and `[::1]`, because Windows usually resolves `localhost` to
> `::1` first. You will see two rows **with the same PID** — that is one agent,
> not a conflict. Two rows with *different* PIDs is the problem.
>
> ```
> TCP    127.0.0.1:8090    0.0.0.0:0    LISTENING    7364
> TCP    [::1]:8090        [::]:0       LISTENING    7364   <- same PID, fine
> ```

### Tills WITHOUT a Valor terminal

In the POS, click **Open Cash Drawer** → **Set up cash drawer** → run the
downloaded `install-cash-drawer-agent.bat`. It installs the agent on **8091**
and verifies it answered.

### Rolling back one PC

Delete `Valor Agent.lnk` from `shell:startup`, rename
`CashDrawerAgent.lnk.disabled` back to `CashDrawerAgent.lnk`, and reboot.

---

## 5. Verify the fix is actually in

The point of the change is that **both work at the same time**. On one till:

| Check | Expected |
|---|---|
| Reboot the PC, log in, wait | exactly **one** agent program running |
| `http://localhost:8090/valor/ping` | `"version": "1.7.0"`, `"drawer": true` |
| Take a card sale on the Valor terminal | approves, POS records it |
| Click **Open Cash Drawer** | drawer opens, "Cash drawer opened" |
| Cash In / Cash Out | drawer opens *(new — it never did before)* |
| Pay with a Cash method | drawer opens |
| Press **Payment** on a cash-only lane | drawer does **not** open until Cash is actually tendered *(it used to fly open on entry)* |
| Do a card sale and open the drawer in the same session | both work, no restart |

To prove the old failure is gone, start a second agent by hand:
`valor-agent.exe` in a command window. It must refuse to start and **name what
is holding the port** rather than dying on "address already in use".

---

## 6. Tests

```bash
bash addons/_ops/counter_agent_tests/run.sh
```

100 tests, `python3` + `node` 18, no Odoo and no hardware. Covers the collision
cases, printer selection, ack/response classification, framing, the
single-flight lock, line-noise byte offsets, unframed serial replies, the
POS-side probing on both agents, and the direct-payment failure
classification.

---

## 7. The cash drawer cable

```
cash drawer  --RJ11/RJ12-->  receipt printer  --USB-->  counter PC
```

The drawer has **no data connection of its own**. It is a solenoid the printer
fires on receiving the ESC/POS kick, so that cable is **required** — this is the
normal POS-station wiring and it is correct as installed.

One consequence worth knowing: with the cable unplugged the agent still reports
`"success": true`, because the printer accepted the bytes. The agent cannot tell
whether a drawer is on the other end. So when `/drawer/printers` shows the right
printer and the drawer still does not open, **check the cable before suspecting
software**. A few drawers are wired to pin 5 instead of pin 2 —
`valor-agent.exe --drawer-pin 5`.
