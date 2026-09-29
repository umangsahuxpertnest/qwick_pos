<!--
  Manual counter-PC test matrix for the cash drawer + Valor agent.

  This is the HANDS-ON half of the testing. The automated half lives in
  addons/_ops/counter_agent_tests/ (100 tests, `bash .../run.sh`) and covers
  everything that can be proved without a till: routing, port collisions,
  printer selection, frame parsing, the single-flight lock, and the POS-side
  probe logic. What follows covers what only real hardware can prove -- the
  drawer physically opening, a card actually approving, and what a reboot does.

  Run it on ONE till before rolling the change out. Deployment steps are in
  DEPLOY_COUNTER_AGENTS.md.
-->

# Counter-PC Test Matrix — Cash Drawer + Valor Agent (two-agent, post-fix)

Repo: `/home/umnag/docker/docker_pos_new_live`
Target layout after the fix:

| Port | Program | Serves | Source |
|---|---|---|---|
| **8090** | `valor-agent` **1.7.0** (`addons/pos_valor_paytech/agent/valor_agent.py`, shipped as `agent/dist/valor-agent.exe`) | Valor card terminal **and** the cash drawer, one process | `valor_agent.py:96`, `:1057`, `:1300` |
| **8091** | `drawer-agent.ps1` **2.0.0** (`addons/em_pos_open_cash_drawer/static/agent/drawer-agent.ps1`) | Cash drawer only (till with no card terminal) | `drawer-agent.ps1:37,48` |

POS tries, in order: `http://localhost:8090/open`, `http://127.0.0.1:8090/open`, `http://localhost:8091/open`, `http://127.0.0.1:8091/open`, 4 s abort each (`static/src/js/pos.js:28-39,51`).

---

## 0. Test rig — do this once before running anything

**0.1 Files on the till**

| What | Where |
|---|---|
| Valor agent | `C:\QwikPOS\ValorAgent\valor-agent.exe` + `Install-Startup.bat` + `READ-ME-FIRST.txt` |
| Drawer agent (only on a till with no card terminal) | `%LOCALAPPDATA%\CashDrawerAgent\drawer-agent.ps1` |
| Drawer agent log | `%LOCALAPPDATA%\CashDrawerAgent\drawer-agent.log` |
| Startup folder | `Win+R` → `shell:startup` (= `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup`) |

**0.2 Standard helper commands** (copy into a Command Prompt; `curl.exe` ships with Windows 10+)

```bat
:: WHO IS LISTENING
netstat -ano | findstr :8090
netstat -ano | findstr :8091
tasklist /FI "IMAGENAME eq valor-agent.exe"

:: HEALTH
curl.exe -s -i http://127.0.0.1:8090/valor/ping
curl.exe -s -i http://127.0.0.1:8091/ping
curl.exe -s     http://127.0.0.1:8090/drawer/printers
curl.exe -s     http://127.0.0.1:8091/printers

:: FIRE THE DRAWER (this really opens it)
curl.exe -s -i http://127.0.0.1:8090/open
curl.exe -s -i http://127.0.0.1:8091/open

:: STOP THEM
taskkill /IM valor-agent.exe /F
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='powershell.exe'\" | Where-Object { $_.CommandLine -like '*drawer-agent.ps1*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"

:: START THEM VISIBLY (so you can read the messages)
C:\QwikPOS\ValorAgent\valor-agent.exe
powershell -ExecutionPolicy Bypass -File "%LOCALAPPDATA%\CashDrawerAgent\drawer-agent.ps1" -Port 8091

:: SQUAT A PORT WITH AN UNRELATED PROGRAM (for A-10 / A-11). Ctrl+C to stop.
powershell -NoProfile -Command "$l=New-Object System.Net.HttpListener; $l.Prefixes.Add('http://127.0.0.1:8090/'); $l.Start(); Write-Host 'squatting 8090'; while($l.IsListening){$c=$l.GetContext(); $b=[Text.Encoding]::UTF8.GetBytes('hello'); $c.Response.OutputStream.Write($b,0,$b.Length); $c.Response.Close()}"
```

**0.3 Reference replies** (anything else is a fail)

```
GET /valor/ping  -> {"ok": true, "service": "valor-agent", "version": "1.7.0", "serial": true, "drawer": true}
GET /ping (8091) -> {"ok": true, "success": true, "service": "cash-drawer-agent", "version": "2.0.0", "port": 8091}
GET /open        -> {"success": true, "ok": true, "printer": "<queue name>", "pin": 2}         HTTP 200
GET /open (bad)  -> {"success": false, "ok": false, "message": "<reason>", "error": "<reason>"} HTTP 200
unknown path     -> HTTP 404, body names which agent answered ("valor-agent" / "cash-drawer-agent")
```

**0.4 Evidence to capture for every failed case:** the black agent window text, `%LOCALAPPDATA%\CashDrawerAgent\drawer-agent.log`, the browser DevTools Console + Network tab, and `netstat -ano | findstr :809`.

---

## 1. Defect → test coverage map

| # | Confirmed defect (file:line) | Covered by |
|---|---|---|
| D1 | `valor_agent.py:1215` SO_REUSEADDR lets a 2nd copy bind on Windows | A-04, A-16, H-1 |
| D2 | `drawer-agent.ps1:50` hard-coded 8090 collision — **the reported bug** | A-01, A-02, A-03, A-14, E-01 |
| D3 | `drawer-agent.ps1:60` no try/catch in the request loop | B-17, B-08, A-08 |
| D4 | `drawer-agent.ps1:29` `Send` reports ok on spool, not on kick | B-08, B-09, B-14, B-16 |
| D5 | `pos.js:47` patched `openCashbox` never called by core (cash in/out) | B-06, B-02 |
| D6 | `models/pos.py:16` help/placeholder/README said 8080 | E-05, G-01, G-02 |
| D7 | `valor_agent.py:355` lossy decode eats the next JSON object | C-12, H-1 |
| D8 | `valor_agent.py:359` only framed replies ever parse | C-13, C-14, H-1 |
| D9 | `valor_agent.py:542` winspool without `use_last_error` → "error 0" | B-08, B-14 |
| D10 | `valor_agent.py:152` TCP had no overall deadline | C-15, H-1 |
| D11 | `dist/Install-Startup.bat:20` shortcut carries no arguments | **A-13 (still open)** |
| D12 | `payment_screen.js:24` auto-open fired on mount | B-03, B-04, B-05 |
| D13 | `valor_controller.py:138` phantom `sent` transactions | **C-07 / A-07 (still open)** |
| D14 | `em_pos_open_cash_drawer/README.md:29` documented the wrong agent | G-01 |
| D15 | `dist/READ-ME-FIRST.txt:88` split `--probe` instructions | G-05 |
| D16 | `dist/` `.exe` is gitignored, installer is committed | **G-03 (still open)** |
| D17 | `CASH_DRAWER_USER_GUIDE.md:119` §4.4 path ≠ installer path | **G-04 (still open)** |

---

## 2. Area A — Port ownership & lifecycle

### A-01 — Fresh boot, unified layout (valor-agent only) — the reported bug
- **Priority:** P0 (blocker regression)
- **Preconditions:** `Install-Startup.bat` has been run once. `shell:startup` contains **`Valor Agent.lnk`** and **no** `CashDrawerAgent.lnk` (or only `CashDrawerAgent.lnk.disabled`). Terminal + receipt printer powered on, drawer cabled to the printer's DK port.
- **Steps:**
  1. Reboot the PC and log in as the cashier account.
  2. Wait 30 s. Run `netstat -ano | findstr :8090` and `tasklist /FI "IMAGENAME eq valor-agent.exe"`.
  3. `curl.exe -s http://127.0.0.1:8090/valor/ping`
  4. `curl.exe -s -i http://127.0.0.1:8090/open`
  5. In the POS, ring one item and pay **by card** on the Valor terminal.
- **Expected:** exactly **one** LISTENING row on 8090 owned by one `valor-agent.exe` PID; ping returns `"drawer": true, "serial": true`; `/open` returns `success:true` and the drawer physically opens; the card sale is approved in the same session — **both work without stopping anything**.
- **Pass/Fail:** FAIL if the drawer works only after killing something, if two PIDs hold 8090, or if `serial`/`drawer` is `false`.

### A-02 — Fresh boot, split layout, drawer agent starts first
- **Priority:** P0
- **Preconditions:** Layout B: `Valor Agent.lnk` **and** `CashDrawerAgent.lnk` both in `shell:startup`; the drawer shortcut's arguments must contain `-Port 8091` (right-click → Properties → Target).
- **Steps:**
  1. Reboot; log in. Wait 30 s.
  2. `netstat -ano | findstr :8090` and `netstat -ano | findstr :8091`.
  3. `curl.exe -s http://127.0.0.1:8091/ping` and `curl.exe -s http://127.0.0.1:8090/valor/ping`.
  4. `type "%LOCALAPPDATA%\CashDrawerAgent\drawer-agent.log"` — read the last start-up block.
  5. POS: click **Open Cash Drawer**, then run a card sale.
- **Expected:** two different PIDs, one on 8091 (`cash-drawer-agent` 2.0.0) and one on 8090 (`valor-agent` 1.7.0); the log's last lines read `Cash-drawer agent v2.0.0 listening on http://localhost:8091/` with **no** "Failed to bind"; both drawer and card sale work in the same login session.
- **Pass/Fail:** FAIL if either agent logs a bind failure, or if only one of the two functions works.

### A-03 — Legacy till: drawer agent still pinned to 8090
- **Priority:** P0 (must produce a *named*, actionable message, not silence)
- **Preconditions:** Stop both agents. Start the drawer agent deliberately on the old port:
  `powershell -ExecutionPolicy Bypass -File "%LOCALAPPDATA%\CashDrawerAgent\drawer-agent.ps1" -Port 8090`
- **Steps:**
  1. In a **new** Command Prompt run `C:\QwikPOS\ValorAgent\valor-agent.exe` (foreground, so the window stays).
  2. Read the banner; then `echo %ERRORLEVEL%` after it exits.
  3. In the POS, attempt a **card** sale on the USB terminal.
- **Expected:** the valor window prints `valor-agent 1.7.0 CANNOT START on 127.0.0.1:8090` followed by *"The OLD PowerShell cash-drawer agent (drawer-agent.ps1) is holding this port"* with the two remedies (delete `CashDrawerAgent.lnk`, or `-Port 8091`); `%ERRORLEVEL%` = `1`; the POS card attempt shows **"the CASH-DRAWER agent is using this port, not the Valor agent"** — not "terminal error / no response".
- **Pass/Fail:** FAIL if the message says only "address already in use", if the POS blames the terminal, or if `%ERRORLEVEL%` is 0.

### A-04 — Technician double-clicks valor-agent.exe while it is already running
- **Priority:** P0 (D1)
- **Preconditions:** one `valor-agent.exe` already running and answering on 8090.
- **Steps:**
  1. Note the PID: `netstat -ano | findstr :8090`.
  2. Double-click `C:\QwikPOS\ValorAgent\valor-agent.exe` again.
  3. Read the second window. Re-run `netstat -ano | findstr :8090`.
  4. `curl.exe -s http://127.0.0.1:8090/valor/ping` five times in a row.
- **Expected:** the second window prints `CANNOT START` + *"Another copy of valor-agent (version 1.7.0) is already running on this PC"* and pauses for Enter; `netstat` still shows **one** PID, the original; all five pings answer identically.
- **Pass/Fail:** FAIL if both windows claim to be listening, or if `netstat` shows two LISTENING rows on 8090 (that is the Windows SO_REUSEADDR defect returning).

### A-05 — Drawer agent started twice on 8091
- **Priority:** P1
- **Preconditions:** drawer agent running on 8091.
- **Steps:** start a second copy by hand:
  `powershell -ExecutionPolicy Bypass -File "%LOCALAPPDATA%\CashDrawerAgent\drawer-agent.ps1" -Port 8091`
- **Expected:** second copy logs `Failed to bind http://localhost:8091/` then a line naming the squatter, then exits (`exit 1`). The first copy still answers `/ping`.
- **Pass/Fail:** FAIL if the second copy appears to start, or if the first one stops answering.

### A-06 — Both agents stopped (nothing listening)
- **Priority:** P0
- **Preconditions:** `taskkill /IM valor-agent.exe /F` + stop the PowerShell drawer agent. `netstat` shows nothing on 8090/8091.
- **Steps:**
  1. POS → **Open Cash Drawer**.
  2. Note the toast, then click **Set up cash drawer** in it.
  3. Run the downloaded `install-cash-drawer-agent.bat`.
  4. Click **Open Cash Drawer** again.
- **Expected:** sticky warning **"Cash drawer agent not running on this PC…"** with a **Set up cash drawer** button (never "Cash drawer opened."); the installer downloads `drawer-agent.ps1` to `%LOCALAPPDATA%\CashDrawerAgent\`, creates `CashDrawerAgent.lnk`, starts it on **8091**, and self-verifies (`The cash-drawer agent is installed and running on port 8091`); step 4 opens the drawer.
- **Pass/Fail:** FAIL if the toast claims the drawer opened, if the installer reports success while `/ping` on 8091 is dead, or if the installer installs on 8090.

### A-07 — Agent killed mid card sale
- **Priority:** P0
- **Preconditions:** unified agent running, card sale started on the POS, terminal showing the amount and waiting for the card.
- **Steps:**
  1. While the terminal is waiting, run `taskkill /IM valor-agent.exe /F`.
  2. Watch the POS payment line.
  3. In Odoo backend open **Valor → Transactions** and look at the newest record.
- **Expected:** POS shows *"Could not reach the Valor bridge agent at http://localhost:8090 …"* and the payment line goes to **Retry** (it must never go to Done); no double charge. **Known open (D13):** the `valor.transaction` stays in state `sent`.
- **Pass/Fail:** FAIL if the line is marked paid, or if the POS hangs with no message past `timeout+15 s`. Record the stranded `sent` record as a known defect, not a new one.

### A-08 — Agent killed mid drawer click (survivability of the request loop)
- **Priority:** P1 (D3)
- **Steps:**
  1. Drawer agent on 8091 running visibly.
  2. Click **Open Cash Drawer** 10 times in a row, quickly.
  3. Between clicks, unplug the receipt printer's USB cable, plug it back in, click again.
  4. Check the agent is still alive: `curl.exe -s http://127.0.0.1:8091/ping`.
- **Expected:** every click is answered (success or a plain failure message); after all the abuse, `/ping` still answers and `drawer-agent.log` shows one `[WARN] Request failed` / `OPEN failed` line per bad attempt — **the process never terminates**.
- **Pass/Fail:** FAIL if `/ping` stops answering at any point, or the log's last line is `Cash-drawer agent stopped.`

### A-09 — PC rebooted mid-sale
- **Priority:** P1
- **Steps:**
  1. Start an order with 3 lines, go to the payment screen, add a partial cash line.
  2. Hard-power-cycle the PC.
  3. Log back in, wait 30 s, reopen the POS session in the browser.
  4. Check `netstat` for 8090 (and 8091 in split layout), then finish the order.
- **Expected:** both agents are back automatically; the POS restores the unpaid order from local storage; the drawer and the card terminal both work without touching anything.
- **Pass/Fail:** FAIL if any agent needs a manual start after reboot, or if the Startup shortcut is missing/disabled.

### A-10 — Port 8090 taken by an unrelated program
- **Priority:** P1
- **Steps:**
  1. Start the squatter listener from §0.2 (answers `200 hello` to everything).
  2. Run `valor-agent.exe` in the foreground; read the banner.
  3. In the POS, attempt a card sale, then click **Open Cash Drawer**.
  4. Recover: stop the squatter, or run `valor-agent.exe --port 8092` and set the Valor Terminal **Agent URL** to `http://localhost:8092` and **Cash Drawer Agent URL** to `http://localhost:8092/open`.
- **Expected:** banner says *"Another program (Server: Microsoft-HTTPAPI/2.0) already owns this port. Start this agent on a free port with --port 8092…"*; the POS card attempt reports *"another program answered on the Valor agent's port"* (**not** a terminal fault); the drawer click falls through to 8091 or reports a port problem, never "Cash drawer opened."; after step 4 both features work on 8092.
- **Pass/Fail:** FAIL if a success toast appears while the squatter is up, or if the POS blames the card terminal.

### A-11 — Port 8091 taken by an unrelated program
- **Priority:** P2
- **Steps:** Same squatter but bound to `http://127.0.0.1:8091/`; start the drawer agent; click **Open Cash Drawer**.
- **Expected:** the drawer agent refuses to start and logs the squatter; the POS (unified agent present on 8090) is unaffected. With no agent on 8090 either, the POS reports a port problem rather than success.
- **Pass/Fail:** FAIL on any "Cash drawer opened." toast.

### A-12 — `Install-Startup.bat` retires the old drawer agent
- **Priority:** P0
- **Preconditions:** a till in the *old broken* state: `CashDrawerAgent.lnk` present and a PowerShell drawer agent running on 8090.
- **Steps:** double-click `C:\QwikPOS\ValorAgent\Install-Startup.bat`; read the output; then `dir "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"`.
- **Expected:** it prints "Found its auto-start entry. Disabling it", renames the shortcut to `CashDrawerAgent.lnk.disabled`, kills the running `powershell.exe` hosting `drawer-agent.ps1`, kills any old `valor-agent.exe`, creates `Valor Agent.lnk`, starts the agent and confirms `Done. Version 1.7.0 is running`.
- **Pass/Fail:** FAIL if the old `.lnk` survives enabled, or if the verification prints `The agent did NOT answer on port 8090`.

### A-13 — Startup shortcut must preserve tuning flags — **KNOWN OPEN (D11)**
- **Priority:** P2
- **Steps:**
  1. Run `valor-agent.exe --printer "TM-T88" --drawer-pin 5`, confirm the drawer opens.
  2. Reboot.
  3. Right-click `shell:startup\Valor Agent.lnk` → Properties → read **Target**; then `curl.exe -s http://127.0.0.1:8090/drawer/printers`.
- **Expected (desired):** the shortcut carries `--printer "TM-T88" --drawer-pin 5` and `"selected"` is still the pinned printer.
- **Actual today:** `Install-Startup.bat:45-47` sets `TargetPath` and `WorkingDirectory` only — **no `$s.Arguments`** — so every flag is lost at reboot.
- **Pass/Fail:** record as FAIL (known open). Interim workaround to verify instead: edit the shortcut's Target by hand and re-run step 2-3; the flags must then survive.

### A-14 — Deliberate split: `--no-drawer` on the unified agent
- **Priority:** P2
- **Steps:**
  1. `valor-agent.exe --no-drawer` and the drawer agent on 8091.
  2. `curl.exe -s http://127.0.0.1:8090/open`
  3. POS → **Open Cash Drawer**.
- **Expected:** 8090 answers HTTP 200 `success:false` with *"This agent was started with --no-drawer…"*; the POS keeps trying and succeeds on 8091 ("Cash drawer opened."); the card terminal still works on 8090.
- **Pass/Fail:** FAIL if the POS stops at the first agent's refusal instead of falling through to 8091.

### A-15 — HttpListener URL ACL ("Access is denied")
- **Priority:** P2
- **Preconditions:** a locked-down PC where a non-admin `HttpListener` cannot reserve the prefix.
- **Steps:** start the drawer agent as the cashier account; read the log; then, once as Administrator:
  `netsh http add urlacl url=http://localhost:8091/ user=Everyone` and the same for `http://127.0.0.1:8091/`; restart the agent.
- **Expected:** the first attempt logs the bind failure **plus** the exact `netsh` remedy line; after the ACL the agent starts as a normal user.
- **Pass/Fail:** FAIL if the remedy is not printed, or if it still fails after the ACL.

### A-16 — Scriptable exit codes (for monitoring / Scheduled Tasks)
- **Priority:** P2
- **Steps:** with 8090 occupied, run `valor-agent.exe & echo EXIT=%ERRORLEVEL%`; with 8091 occupied, run the ps1 and `echo EXIT=%ERRORLEVEL%`.
- **Expected:** both print `EXIT=1`.
- **Pass/Fail:** FAIL on `EXIT=0` (a supervisor would treat a dead agent as healthy).

---

## 3. Area B — Cash drawer

### B-01 — Button on the product screen
- **Priority:** P0
- **Preconditions:** POS config: **Open Cash Drawer** = on; agent running; drawer cabled into the printer.
- **Steps:** open the POS → product screen → click **Open Cash Drawer** (next to Pay).
- **Expected:** drawer physically opens within ~1 s; green toast **"Cash drawer opened."**; DevTools Network shows `GET http://localhost:8090/open` → 200.
- **Pass/Fail:** FAIL if the toast appears without the drawer moving (then run B-07/B-08 to find out which failure it is), or if no button is rendered.

### B-02 — Button on the payment screen
- **Priority:** P0
- **Steps:** add a line → **Payment** → click **Open Cash Drawer** in the payment buttons column.
- **Expected:** identical to B-01.
- **Pass/Fail:** FAIL if the button is missing (template `PaymentScreenButtons` extension, `static/src/xml/pos.xml:20`) or does nothing.

### B-03 — Auto-open when a Cash payment method is selected
- **Priority:** P0 (D12)
- **Preconditions:** **Auto-open Drawer on Cash Payment** = on.
- **Steps:**
  1. Add a $5 item → **Payment**. **Do not touch anything for 10 s.**
  2. Now click the **Cash** method tile.
  3. Press **Back**, then re-enter **Payment** and click **Cash** again.
- **Expected:** step 1 — drawer stays **shut** (nothing fires on mount); step 2 — drawer opens once, as the cash line is created; step 3 — opens once more (one kick per created cash line, never on screen entry).
- **Pass/Fail:** FAIL if the drawer opens in step 1 on a cash-only lane — that is the audit/shrinkage defect returning.

### B-04 — Auto-open must not fire when the payment line is refused
- **Priority:** P1 (D12)
- **Preconditions:** a POS config with **Cash Rounding** enabled and a rounding method that makes `check_cash_rounding_has_been_well_applied()` fail (or, simpler: an electronic payment already in progress on the order).
- **Steps:** trigger the refusal path, then click **Cash**.
- **Expected:** no payment line is added **and** the drawer stays shut (the check is `added === true`, `payment_screen.js:31`).
- **Pass/Fail:** FAIL if the drawer opens on a sale the POS refused a line for.

### B-05 — Card payment method never auto-opens
- **Priority:** P0
- **Steps:** payment screen → click the **Valor / Card** method.
- **Expected:** the terminal prompts; the drawer stays shut.
- **Pass/Fail:** FAIL on any drawer kick for a non-cash method.

### B-06 — Cash In / Cash Out opens the drawer
- **Priority:** P0 (D5 — core never calls the patched method)
- **Steps:** POS hamburger menu → **Cash In/Out** → enter $20 In → confirm.
- **Expected:** the dialog opens immediately **and** the drawer opens (`pos.js:116` patches `cashMove`, not only `openCashbox`); the cash move is recorded as usual.
- **Pass/Fail:** FAIL if the money is recorded while the drawer stays locked.

### B-07 — Drawer-to-printer cable unplugged (documented limitation)
- **Priority:** P0
- **Steps:** unplug the RJ11/RJ12 cable from the printer's **DK** port; click **Open Cash Drawer**; then plug it back in and click again.
- **Expected:** with the cable out the POS still shows **"Cash drawer opened."** and the drawer does not move — *the printer accepts the bytes either way and cannot report the missing cable*; with the cable back in, the drawer opens.
- **Pass/Fail:** this is the **documented, accepted** behaviour (`README.md`, guide §6). FAIL only if the guide/troubleshooting table no longer states it, or if the drawer fails to open once the cable is restored.

### B-08 — Printer out of paper / queue paused
- **Priority:** P0 (D4 + D9)
- **Steps:**
  1. Remove the paper roll, or Settings → Printers → the receipt queue → **Pause printing**.
  2. `curl.exe -s -i http://127.0.0.1:8090/open` (and on 8091 in split layout).
  3. Click **Open Cash Drawer** in the POS **five** times.
  4. Reload the paper / resume the queue and watch the drawer.
- **Expected:** every attempt returns HTTP 200 with `"success": false` and a message naming the printer and a **non-zero** Windows error code (e.g. *"the printer 'EPSON TM-T88V Receipt' refused the job (Windows error 1905)"*); the POS shows the sticky warning *"Could not open the cash drawer: … Check the receipt printer is on and online…"*; after step 4 the drawer does **not** bang open five queued times.
- **Pass/Fail:** FAIL on any `success: true`, on `Windows error 0`, or on a burst of queued kicks when the queue resumes.

### B-09 — Receipt printer powered off (USB still plugged)
- **Priority:** P0
- **Steps:** switch the printer off at the mains; `curl.exe -s http://127.0.0.1:8090/open`; click the POS button; switch it on and retry.
- **Expected:** `success:false` with a reason (offline/refused the job) and a non-zero error code; POS shows the sticky warning; after power-on the next click opens the drawer with no agent restart.
- **Pass/Fail:** FAIL on a success claim while the printer is off.

### B-10 — No receipt printer and no default printer
- **Priority:** P1
- **Preconditions:** remove/disable the receipt queue; clear the Windows default (Settings → Printers → uncheck "Let Windows manage…", then leave nothing default).
- **Steps:** `curl.exe -s http://127.0.0.1:8090/drawer/printers` then `curl.exe -s http://127.0.0.1:8090/open`; also `valor-agent.exe --list-printers`.
- **Expected:** *"No receipt printer found and no Windows default printer is set. Installed: …"*, and the agent **still starts** and still serves card payments (the startup banner says `cash drawer NOT READY (...)`).
- **Pass/Fail:** FAIL if the agent refuses to start, or if card payments stop working because the printer is absent.

### B-11 — Default printer is "Microsoft Print to PDF"
- **Priority:** P0
- **Preconditions:** no thermal queue installed; default = Microsoft Print to PDF.
- **Steps:** `curl.exe -s http://127.0.0.1:8090/drawer/printers`; then `/open`; then install/enable the Epson queue and repeat.
- **Expected:** `"selected": ""` with `"error": "The default printer is 'Microsoft Print to PDF', which is not a receipt printer…"`; `/open` returns `success:false`; **no PDF save dialog ever appears**. Once the Epson exists, `selected` becomes the Epson without any config change.
- **Pass/Fail:** FAIL if a pseudo-printer is ever selected or a PDF dialog opens.

### B-12 — Non-Epson receipt printer (Star / Bixolon / XPrinter / Rongta)
- **Priority:** P1
- **Steps:** on a till with e.g. `Star TSP143 (TSP100)` or `XP-80C` installed, `curl.exe -s http://127.0.0.1:8090/drawer/printers`, then `/open`.
- **Expected:** `selected` is the thermal queue (matched on `star tsp`/`tsp100`/`xprinter`/`xp-80`/`80mm`… hints), not the office laser; drawer opens.
- **Pass/Fail:** FAIL if it picks an unrelated queue; workaround to verify: `valor-agent.exe --printer "TSP100"` / `drawer-agent.ps1 -Printer "TSP100"` must then select it.

### B-13 — Shared network print queue (`\\SERVER\EPSON TM-T88`)
- **Priority:** P1
- **Preconditions:** the receipt printer is a **shared** queue connected from another PC.
- **Steps:** `curl.exe -s http://127.0.0.1:8090/drawer/printers` — pipe it through a JSON parser:
  `powershell -NoProfile -Command "(Invoke-WebRequest http://127.0.0.1:8090/drawer/printers -UseBasicParsing).Content | ConvertFrom-Json | Format-List"`
  then `/open` and the POS button.
- **Expected:** the backslashes in the queue name come back **escaped** and the body parses as JSON (`ConvertFrom-Json` must not error); the drawer opens and the POS shows the success toast.
- **Pass/Fail:** FAIL if the JSON is unparseable (the POS then reports failure for a drawer that actually opened), or if the drawer opens but the toast says it failed.

### B-14 — Print Spooler service stopped
- **Priority:** P1 (D9)
- **Steps:**
  1. As Administrator: `net stop spooler`
  2. `curl.exe -s http://127.0.0.1:8090/open` and `curl.exe -s http://127.0.0.1:8091/open`
  3. `net start spooler`, then retry both.
- **Expected:** `success:false`, message *"Cannot open printer '<name>' (Windows error 1722/6/5). Is the Print Spooler service running?"* — a **non-zero** code and the spooler hint; both agents stay alive (`/ping` still answers); after restart, `/open` works again without restarting the agents.
- **Pass/Fail:** FAIL on `Windows error 0`, on a dead agent, or on a success claim.

### B-15 — Drawer wired to connector pin 5
- **Priority:** P2
- **Steps:** with the drawer on pin 5, click the POS button (pin 2 default → no movement), then restart: `valor-agent.exe --drawer-pin 5` (or `drawer-agent.ps1 -Pin 5`) and click again.
- **Expected:** `/open` reports `"pin": 5` and the drawer opens; no code edit needed.
- **Pass/Fail:** FAIL if `--drawer-pin 5` is rejected or the reply still says pin 2.

### B-16 — Rapid double click / concurrent kicks
- **Priority:** P2
- **Steps:** click **Open Cash Drawer** twice within half a second; also run two curls in parallel:
  `start curl.exe -s http://127.0.0.1:8090/open` (twice).
- **Expected:** both requests answered; the spooler handle is serialized by `_DRAWER_LOCK`; no crash, no error 6/ERROR_INVALID_HANDLE; at most two kicks.
- **Pass/Fail:** FAIL on an agent crash, a hang, or a winspool handle error.

### B-17 — POS 4-second abort while the printer is busy (loop survivability)
- **Priority:** P0 (D3 — the "dead for the rest of the shift" defect)
- **Preconditions:** drawer agent on 8091 (this case targets the PowerShell loop specifically).
- **Steps:**
  1. Queue a long print job so the spooler is busy: print a 20-page document to the receipt queue.
  2. Immediately click **Open Cash Drawer** in the POS (the fetch aborts at 4 s — `pos.js:51`).
  3. Wait for the spooler to drain.
  4. Click **Open Cash Drawer** again, and run `curl.exe -s http://127.0.0.1:8091/ping`.
  5. `type "%LOCALAPPDATA%\CashDrawerAgent\drawer-agent.log"`
- **Expected:** step 2 may show a warning toast; step 4 works normally; `/ping` answers; the log contains at most `[ERROR] Request failed: …` and **not** `Cash-drawer agent stopped.` The agent survives the browser hanging up mid-reply.
- **Pass/Fail:** FAIL if every later click shows "Cash drawer agent not running on this PC" until the agent is restarted.

### B-18 — Hidden-run observability (log file)
- **Priority:** P2
- **Steps:** with the agent started from the Startup shortcut (hidden), click the POS button twice, then open `%LOCALAPPDATA%\CashDrawerAgent\drawer-agent.log`.
- **Expected:** the log exists and holds the start-up banner, the chosen printer, and one `OPEN ok`/`OPEN failed` line per click; it rolls to `.old` past ~1 MB.
- **Pass/Fail:** FAIL if the log is missing or empty (a hidden agent with no log is undiagnosable).

### B-19 — Pinned printer name that does not exist
- **Priority:** P2
- **Steps:** `valor-agent.exe --printer "NOSUCHPRINTER"`; then `curl.exe -s http://127.0.0.1:8090/open`.
- **Expected:** `success:false`, *"Printer 'NOSUCHPRINTER' is not installed on this PC. Installed: …"* listing the real queues; card payments unaffected.
- **Pass/Fail:** FAIL if it silently falls back to another queue or if the agent exits.

---

## 4. Area C — Valor USB card terminal

> Payload used for harmless probes below is a **reprint of the last receipt** (`TRAN_CODE: "11"`): it moves no money.

### C-01 — Ping
- **Priority:** P0
- **Steps:** `curl.exe -s -i http://127.0.0.1:8090/valor/ping`; then `curl.exe -s -i "http://127.0.0.1:8090/valor/ping?t=1"`.
- **Expected:** both HTTP 200 with `"service":"valor-agent","version":"1.7.0","serial":true,"drawer":true`, and headers `Access-Control-Allow-Origin: *` and `Access-Control-Allow-Private-Network: true`. A cache-busting query string must **not** 404.
- **Pass/Fail:** FAIL on 404 for the query-string form, on `serial:false` (pyserial missing from the build), or on missing CORS headers.

### C-02 — Serial port listing
- **Priority:** P0
- **Steps:** `curl.exe -s http://127.0.0.1:8090/valor/usb/ports` with the terminal plugged in; unplug it and repeat.
- **Expected:** plugged in → at least one entry whose `description`/`hwid` matches a USB-serial device (`COM3`, "USB Serial", CH340/CP210/Newland…); unplugged → `{"ok": true, "ports": []}` (or the list without that device).
- **Pass/Fail:** FAIL if the terminal is connected, in USB Listening mode, and no port appears (then it is a Windows driver problem — record the `hwid`).

### C-03 — Approved sale (USB)
- **Priority:** P0
- **Preconditions:** Valor Terminal record: Connection Mode = **USB (Direct Serial)**, Serial Port **blank**, Baud **9600**, Agent URL `http://localhost:8090`. Terminal app version ≥ 3.0.46, Connection Mode = USB in the Valor portal + Parameter Download done.
- **Steps:** ring $1.00 → **Payment** → Valor method → tap/insert a test card → approve.
- **Expected:** the amount appears on the terminal within ~2 s; the approval returns into the POS; the payment line goes **Done** with the card brand/last-4 written back; the `valor.transaction` record moves to **approved**; POS lets you Validate.
- **Pass/Fail:** FAIL if the line stays Retry on an approved card, or if the receipt data is missing.

### C-04 — Declined sale
- **Priority:** P0
- **Steps:** use a test card/amount that declines.
- **Expected:** POS shows **"Payment declined: <reason text from the terminal>"** — never an empty "Terminal error:"; line goes to **Retry**; transaction recorded as declined.
- **Pass/Fail:** FAIL if the reason is blank or the line is marked Done.

### C-05 — Customer cancels on the keypad
- **Priority:** P0
- **Steps:** start a sale, press the red **X / Cancel** on the terminal.
- **Expected:** the POS returns promptly (not after 185 s) with *"cancelled or timed out on the terminal (STATE=-1)"*; line goes to Retry. The `STATE:"-1"` reply must **not** be swallowed as an acknowledgement.
- **Pass/Fail:** FAIL if the POS waits out the full timeout, or reports success.

### C-06 — Terminal unplugged mid-sale
- **Priority:** P0
- **Steps:** start a sale; when the terminal shows the amount, pull the USB cable; wait.
- **Expected:** POS reports a terminal/serial error (not "agent not running"), line → Retry; the agent stays alive (`/valor/ping` still answers) and the COM lock is released — replug and the **next** sale works with no agent restart.
- **Pass/Fail:** FAIL if a later sale reports *"A card payment is already running on this terminal"* forever (leaked lock), or if the agent dies.

### C-07 — Terminal not in USB Listening mode
- **Priority:** P0
- **Steps:** set the terminal's Connection Mode away from USB (or skip the Parameter Download); attempt a sale; then run `valor-agent.exe --probe`.
- **Expected:** POS shows a terminal error after the wait, naming what happened; `--probe` prints *"Nothing replied on any framing at any baud…"* pointing at USB Listening mode rather than framing. **Known open (D13):** a `valor.transaction` in state `sent` is left behind per attempt — count them and report.
- **Pass/Fail:** FAIL if the POS blames the cash drawer or the agent install; note the phantom `sent` records as the known open defect.

### C-08 — Two sales fired at once (single-flight on the COM port)
- **Priority:** P0
- **Steps:**
  1. Start a card sale from till browser tab A; leave the terminal waiting.
  2. From a second tab / second window on the same PC, start another card sale immediately. (Equivalent CLI check: run two of these at once)
     ```bat
     curl.exe -s -X POST http://127.0.0.1:8090/valor/usb/transact -H "Content-Type: application/json" -d "{\"port\":null,\"baud\":9600,\"payload\":{\"TRAN_MODE\":\"0\",\"TRAN_CODE\":\"11\"},\"timeout\":30}"
     ```
- **Expected:** the second call returns immediately with `{"ok": false, "error": "A card payment is already running on this terminal. Finish or cancel it on the terminal keypad before starting another."}`; the first sale completes normally; the two requests are never interleaved on the wire.
- **Pass/Fail:** FAIL if both requests reach the terminal (garbled framing), or if the second one hangs until the timeout.

### C-09 — Timeout at 185 s
- **Priority:** P1
- **Steps:** start a sale and **do nothing** at the terminal. Start a stopwatch.
- **Expected:** the agent gives up at ~185 s with *"Terminal did not respond within 185s"* (or "acknowledged then went quiet"); the browser's own abort is at `timeout+15 s` so the **agent's** message is what the cashier sees; line → Retry. The message must distinguish "never heard from the terminal" from "took our request then went quiet" (the second means the sale may have completed — check the terminal's own report before re-running).
- **Pass/Fail:** FAIL if the cashier gets a bare "Failed to fetch", or if the wait is silently shorter/longer than the configured timeout.

### C-10 — Partial approval
- **Priority:** P1
- **Preconditions:** a prepaid/gift test card with less balance than the sale amount.
- **Steps:** ring $50, pay with a card holding $20.
- **Expected:** the POS records the **$20 as a split tender** (direct mode has no remote reversal — it must *not* claim a reversal), leaving $30 due; the cashier can take the balance in cash (and B-03's auto-open then fires for the cash line).
- **Pass/Fail:** FAIL if the POS claims a reversal, marks the order fully paid, or discards the captured $20.

### C-11 — Cashier presses Cancel in the POS during an in-flight direct sale
- **Priority:** P1
- **Steps:** start a sale; press **Cancel** in the POS payment line while the terminal is waiting.
- **Expected:** the POS tells the cashier the cancel must be done **on the terminal keypad** (direct USB/TCP mode has no remote cancel); no phantom "cancelled" while the terminal is still holding the card.
- **Pass/Fail:** FAIL if the POS marks it cancelled while the terminal then approves (money moves with no POS line).

### C-12 — Non-UTF-8 byte in the terminal reply (regression, D7)
- **Priority:** P0 — automated
- **Steps:** on any machine with python3: `python3 addons/_ops/counter_agent_tests/test_valor_agent.py` and read `test_byte_offsets_survive_non_ascii`.
  Field equivalent: run a sale with a cardholder name carrying an accent (é) or a decline message with a curly apostrophe.
- **Expected:** the approval response parses and returns in seconds; **never** "Terminal did not respond within 185s" for an approved card.
- **Pass/Fail:** FAIL if the automated case fails, or if an accented cardholder reproducibly times out.

### C-13 — Unframed reply / framing mismatch (D8)
- **Priority:** P1
- **Steps:**
  1. `valor-agent.exe --probe` in the agent folder (sends a harmless reprint at 9600/115200/19200/38400, both framings).
  2. If the terminal answers only on `ctrl`, restart with `valor-agent.exe --framing ctrl` and re-run a sale.
- **Expected:** `--probe` prints exactly which baud + framing produced a reply; a terminal that answers **without** `<STX>/<ETX>` wrappers is still parsed and returned, not timed out with the answer in the buffer.
- **Pass/Fail:** FAIL if the terminal visibly approves but the agent waits out the full timeout — capture the `--probe` output and escalate.

### C-14 — TCP (LAN) terminal path + dribbling device
- **Priority:** P2
- **Steps:**
  1. Terminal in TCP mode showing its IP and "Server is Waiting for Transaction"; Valor Terminal record = TCP (Local Network) with that IP, port 5000. The full TCP matrix (agent 1.8.0) is in `VALOR_TCP_TEST_CASES.md`.
  2. Run a $1 sale.
  3. Regression for D10: `python3 addons/_ops/counter_agent_tests/test_valor_agent.py` → `test_overall_deadline_bounds_a_dribbling_terminal`.
- **Expected:** the sale behaves as C-03; a device that emits one keepalive byte every 100 s is cut off at the **overall** deadline, and the agent does not accumulate stuck threads/sockets over a shift.
- **Pass/Fail:** FAIL if `netstat -ano | findstr ESTABLISHED` shows sockets to the terminal piling up after several abandoned sales.

### C-15 — Unknown route on the card port
- **Priority:** P2
- **Steps:** `curl.exe -s -i http://127.0.0.1:8090/nope` and `curl.exe -s -i http://127.0.0.1:8091/valor/usb/transact`
- **Expected:** both HTTP **404** with a body naming which agent answered (`valor-agent` / `cash-drawer-agent`, the latter adding "it only serves /open, /ping and /printers"). Never HTTP 200 "unknown route" — that is what once made a port collision look like a card-machine fault.
- **Pass/Fail:** FAIL on any 200 for an unknown path.

---

## 5. Area D — Both features at once

### D-01 — Drawer kick while a card sale is in flight (same agent, same port)
- **Priority:** P0
- **Preconditions:** unified agent on 8090; terminal waiting for a card on a $20 sale.
- **Steps:**
  1. With the terminal prompting, click **Open Cash Drawer** in the POS (or `curl.exe -s http://127.0.0.1:8090/open` from a second window).
  2. Then complete the card payment at the terminal.
- **Expected:** the drawer opens within ~1 s **while the card sale is still pending** (the HTTP server is threaded; the drawer lock and the COM lock are independent); the card approval still returns to the POS afterwards.
- **Pass/Fail:** FAIL if `/open` blocks until the card sale finishes, if the card sale is aborted by the drawer request, or if either returns an error.

### D-02 — Mixed tender: card then cash on one order
- **Priority:** P0
- **Steps:** $60 order → $40 on the card (approved) → then select **Cash** for the $20 balance → Validate.
- **Expected:** card leg completes; selecting Cash auto-opens the drawer once; the receipt prints; the order closes with both tenders recorded.
- **Pass/Fail:** FAIL if the drawer kick disturbs the card line, or if the receipt print and drawer kick collide in the spooler (watch for a `success:false` from a busy queue).

### D-03 — Split layout under load (8090 card, 8091 drawer)
- **Priority:** P1
- **Steps:** repeat D-01 with `valor-agent.exe --no-drawer` on 8090 and `drawer-agent.ps1 -Port 8091`.
- **Expected:** the POS's 8090 attempt returns `--no-drawer`, it falls through to 8091 and opens the drawer while the card sale is pending; both agents survive.
- **Pass/Fail:** FAIL if either agent stops answering after the concurrent hit.

### D-04 — Shift soak (leak check)
- **Priority:** P1
- **Steps:** over 30 minutes run 20 cash sales (each auto-opening the drawer), 10 card sales, 3 cancellations and 2 timeouts. Then check:
  `tasklist /FI "IMAGENAME eq valor-agent.exe"` (memory), `netstat -ano | findstr :8090 | find /c "ESTABLISHED"`.
- **Expected:** memory roughly flat; no growing pile of ESTABLISHED sockets; both features still work at the end without a restart.
- **Pass/Fail:** FAIL on steadily growing memory/socket counts or on any feature that needs a mid-shift restart.

---

## 6. Area E — Odoo configuration

### E-01 — Agent URL blank (the supported setting)
- **Priority:** P0
- **Steps:** Settings → Point of Sale → **Open Cash Drawer**: leave **Cash Drawer Agent URL** empty → Save → reload the POS → click the button → check DevTools Network.
- **Expected:** requests in this order: `localhost:8090/open`, `127.0.0.1:8090/open`, `localhost:8091/open`, `127.0.0.1:8091/open`, stopping at the first `success:true`. Field help and placeholder must read **8090 then 8091** (never 8080).
- **Pass/Fail:** FAIL if any request goes to 8080 or to the cloud domain.

### E-02 — Custom local port
- **Priority:** P1
- **Steps:** run `valor-agent.exe --port 8092`; set **Cash Drawer Agent URL** = `http://localhost:8092` (no `/open`) → Save → hard-refresh the POS (Ctrl+F5) → click the button. Repeat with `http://localhost:8092/open` and with a trailing slash `http://localhost:8092/`.
- **Expected:** all three forms work — the POS appends `/open` when missing and strips trailing slashes; **only** 8092 is called (the default candidates are dropped).
- **Pass/Fail:** FAIL if any form 404s or if the POS still calls 8090/8091.

### E-03 — Non-localhost agent URL is ignored, loudly
- **Priority:** P1
- **Steps:** set the field to `https://david.qwiktech.io/open` → Save → reload POS → click the button with DevTools Console open.
- **Expected:** a console warning *"Cash Drawer Agent URL … is not a localhost address and was ignored; falling back to …"*, and the POS falls back to 8090/8091 and the drawer still opens.
- **Pass/Fail:** FAIL if the cloud URL is actually requested, or if the setting is ignored with no warning.

### E-04 — Legacy port 8080 typed into the field
- **Priority:** P1 (D6)
- **Steps:** set `http://localhost:8080/open` → Save → reload → click the button.
- **Expected:** it is accepted (a legal localhost URL) but nothing answers → the POS shows **"Cash drawer agent not running on this PC"** with the setup button — a clear failure, not a silent CORS mystery. Clearing the field restores normal operation. Confirm no documentation anywhere still recommends 8080.
- **Pass/Fail:** FAIL if the field's help text, the view placeholder, the README or the guide mentions 8080 as a target.

### E-05 — Feature flags off
- **Priority:** P0
- **Steps:**
  1. **Open Cash Drawer** = off → Save → reload POS. Check the product and payment screens, and do a Cash In.
  2. Re-enable it, set **Auto-open Drawer on Cash Payment** = off → reload → select Cash on the payment screen, then click the button by hand.
- **Expected:** (1) no button on either screen, and Cash In does **not** kick the drawer; (2) selecting Cash does not open the drawer but the manual button still does.
- **Pass/Fail:** FAIL if any drawer kick happens with the master flag off.

### E-06 — Multiple POS configs on one database
- **Priority:** P1
- **Steps:** Config A: drawer on + auto-open on. Config B: drawer off. Open each in turn on the same PC.
- **Expected:** the button and auto-open follow the **config**, not the PC; switching between them needs only a POS reload.
- **Pass/Fail:** FAIL if config B shows the button, or if config A's settings leak into B.

### E-07 — Two tills on the same LAN
- **Priority:** P0
- **Steps:** PC-1 and PC-2 both running agents, both in the same store. On PC-1 click **Open Cash Drawer**; watch **both** drawers. Repeat from PC-2.
- **Expected:** only the clicking PC's drawer opens — the call goes to that PC's own `localhost`; there is nothing per-till to map in Odoo.
- **Pass/Fail:** FAIL if the wrong drawer opens (that means an agent URL points at a LAN IP — see E-03).

### E-08 — Valor Terminal Agent URL blank
- **Priority:** P1
- **Steps:** clear **Agent URL** on the Valor Terminal record → Save → reload POS → run a card sale; watch DevTools Network.
- **Expected:** the POST goes to `http://localhost:8090/valor/usb/transact` (the model default), and the sale works.
- **Pass/Fail:** FAIL if the request goes anywhere else or the sale errors on a blank field.

### E-09 — Module upgrade / asset regeneration
- **Priority:** P1
- **Steps:** after deploying a change:
  ```bash
  odoo -d <STORE_DB> -u em_pos_open_cash_drawer,pos_valor_paytech --no-http --stop-after-init
  psql -U odoo -d <STORE_DB> -c "DELETE FROM ir_attachment WHERE url LIKE '/web/assets/%' OR name LIKE '%.assets_%';"
  ```
  restart Odoo, hard-refresh the POS.
- **Expected:** no white screen; the POS loads; the drawer button is present; Network shows 8090/8091 (not 8080).
- **Pass/Fail:** FAIL on a white screen (assets not regenerated) or on stale ports being called — see F-05.

---

## 7. Area F — Browser

### F-01 — Chrome Local Network Access permission prompt
- **Priority:** P0 (this silently breaks everything and logs nothing)
- **Preconditions:** a Chrome profile that has never granted the POS origin local-network access (create a fresh profile).
- **Steps:**
  1. Open the POS over **https**, click **Open Cash Drawer**.
  2. If a permission prompt appears, click **Allow**; if not, click the padlock → **Site settings** → **Local network access** → **Allow** → reload.
  3. Click the button again.
- **Expected:** before the grant the POS says the agent is not running / "Failed to fetch" and the **agent log shows nothing at all** (the request never left the browser, console shows *"Permission was denied for this request to access the `loopback` address space"*). After the grant, the drawer opens.
- **Pass/Fail:** FAIL if granting the permission does not fix it (then it is a real agent fault — go to A-06/B-08).
- **Note for the technician:** `http://localhost:8090/valor/ping` typed in the **address bar** is a top-level navigation and is **never** blocked — a healthy ping page proves nothing about the POS.

### F-02 — Fleet policy instead of per-PC clicks
- **Priority:** P1
- **Steps:** push the Chrome policy for the POS origin, then on the till open `chrome://policy` → **Reload policies** and search for the local-network/private-network entry; open the POS in a fresh profile and click the button without touching any prompt.
- **Expected:** the policy shows as applied with the POS origin in its value, and the drawer opens with no prompt.
- **Pass/Fail:** FAIL if the policy is listed but the fetch is still blocked — re-check the exact policy name on `chrome://policy` (Google renamed it during the PNA → LNA transition).

### F-03 — Incognito / guest window
- **Priority:** P2
- **Steps:** open the POS in Incognito, click the button.
- **Expected:** it prompts again (incognito wipes the grant on close). Document that stores must use a **normal** window.
- **Pass/Fail:** informational — FAIL only if a normal window also lost the grant.

### F-04 — Mixed content: https page → http://localhost agent
- **Priority:** P1
- **Steps:** with the POS on https, click the button; check the Console for a mixed-content block.
- **Expected:** no mixed-content error — loopback is exempt; the only gate is F-01's permission.
- **Pass/Fail:** FAIL if the console reports the request blocked as insecure content (that would mean a non-loopback URL crept into the config — see E-03).

### F-05 — Stale cached POS asset bundle
- **Priority:** P1
- **Steps:**
  1. After an upgrade, open the POS **without** clearing the cache; click the button; watch Network.
  2. Then hard-refresh (Ctrl+Shift+R) and repeat.
- **Expected:** step 2 must show `8090` then `8091`. If step 1 shows `8080`, or only one candidate port, the bundle is stale → re-run the `ir_attachment` delete from E-09 and hard-refresh.
- **Pass/Fail:** FAIL if the correct ports never appear even after the asset flush + hard refresh.

### F-06 — Microsoft Edge
- **Priority:** P2
- **Steps:** repeat F-01 and B-01 in Edge on the same PC.
- **Expected:** identical behaviour (same Chromium gate, same site permission).
- **Pass/Fail:** FAIL if Edge cannot be made to work at all.

---

## 8. Area G — Docs, installers, packaging (a technician must be able to follow them cold)

### G-01 — `em_pos_open_cash_drawer/README.md` is the truth
- **Priority:** P0 (D14)
- **Steps:** read the README front to back on a clean machine and follow only what it says.
- **Expected:** it describes **drawer-agent.ps1 2.0.0 on 8091** and **valor-agent 1.7.0 on 8090**, the drawer→printer→PC chain, and never sends anyone to `QwikPOS_v1_Windows7.exe` on 8080 or to a POST that returns HTTP 411.
- **Pass/Fail:** FAIL on any 8080 instruction or any step whose own documented outcome is an error. (Note: `static/agent/QwikPOS_v1_Windows7.exe` is still in the repo — confirm nothing references it.)

### G-02 — Field help / placeholder vs. code
- **Priority:** P1 (D6)
- **Steps:** in Odoo, hover the **Cash Drawer Agent URL** help icon and read the placeholder.
- **Expected:** both say "leave empty — tries 8090 then 8091"; the ports must match `pos.js` and `controllers/main.py:15` (`AGENT_PORT = 8091`).
- **Pass/Fail:** FAIL on any mention of 8080.

### G-03 — A store can actually obtain a working `valor-agent.exe` — **KNOWN OPEN (D16)**
- **Priority:** P1
- **Steps:**
  1. `git clone` the repo into a clean directory.
  2. `ls addons/pos_valor_paytech/agent/dist/`
  3. Copy that folder to a Windows PC and double-click `Install-Startup.bat`.
- **Expected (desired):** the folder contains a runnable `valor-agent.exe` or the README names the exact place to download a built one.
- **Actual today:** `.gitignore:29` (`*.exe`) excludes `dist/valor-agent.exe` while `Install-Startup.bat` and `READ-ME-FIRST.txt` are committed, so a fresh clone yields *"ERROR: valor-agent.exe was not found next to this file."* and the only alternative is installing Python + pyserial + PyInstaller on a till.
- **Pass/Fail:** record as FAIL (known open) until a release artifact (or a documented build/download location) exists.

### G-04 — Guide §4.3/§4.4 manual path vs. the installer path — **KNOWN OPEN (D17)**
- **Priority:** P1
- **Steps:**
  1. Run the one-click installer (`/cash_drawer/agent/installer.bat`) — it writes `%LOCALAPPDATA%\CashDrawerAgent\drawer-agent.ps1` and a matching `CashDrawerAgent.lnk`.
  2. Now also run the §4.4 PowerShell block from `CASH_DRAWER_USER_GUIDE.md` (as a thorough technician would).
  3. Reboot. `netstat -ano | findstr :8091`.
- **Expected (desired):** the drawer agent is listening after the reboot.
- **Actual today:** §4.3/§4.4 use `$env:LOCALAPPDATA\drawer-agent.ps1` (no `CashDrawerAgent\` subfolder), so step 2 overwrites the shortcut with a target that does not exist; verification at guide line 126 still "passes" because the `.lnk` is there, and the agent silently never starts again.
- **Pass/Fail:** record as FAIL (known open). Interim check for the field: after any manual §4.4 run, open the shortcut's Target and confirm the `.ps1` path really exists.

### G-05 — `READ-ME-FIRST.txt` troubleshooting is followable by a store clerk
- **Priority:** P2 (D15)
- **Steps:** read the "IF SOMETHING GOES WRONG" section aloud to a non-technical person and have them act on the "wrong data format" entry.
- **Expected:** they end up running `valor-agent.exe --probe` in a command window in the agent folder and sending its output to support — the `--probe` instruction and its "it prints which wire format the machine accepts / send that output to support" sentences are contiguous (currently lines 143-151).
- **Pass/Fail:** FAIL if a reader sends a Valor Portal screenshot instead of `--probe` output.

### G-06 — Installer refuses to double-install on a unified till
- **Priority:** P1
- **Steps:** on a PC where `valor-agent` 1.7.0 is running on 8090, download and run `install-cash-drawer-agent.bat` from the POS toast.
- **Expected:** it detects the unified agent (`/valor/ping` → `service=valor-agent`, `drawer=true`), prints *"The Valor agent on this PC already opens the cash drawer. You do NOT need this separate cash-drawer agent. Nothing was installed."* and exits without creating a shortcut.
- **Pass/Fail:** FAIL if it installs a second agent anyway (re-creating the two-program setup this whole fix removes).

---

## 9. Area H — Automated regression (run before every deployment, no hardware needed)

### H-1 — Full counter-agent suite
- **Priority:** P0
- **Steps:** on any machine with python3 and node 18+:
  ```bash
  bash /home/umnag/docker/docker_pos_new_live/addons/_ops/counter_agent_tests/run.sh
  ```
- **Expected:** `ALL SUITES PASSED`. Verified green on 2026-09-18: python `test_valor_agent.py` (route parsing, ack detection, non-ASCII byte offsets, both framings, printer selection incl. PDF-default refusal, USB single-flight + lock release, port-squatter identification incl. *never probing `/open`*, ack-then-silence, dribbling-terminal deadline, **no SO_REUSEADDR on Windows**, second-bind refusal, dual-stack loopback, non-zero exit code, CORS/PNA headers), node `drawer_probe.test.mjs` (22 passed — candidate order, 404 fall-through, explicit `success:true` requirement, auto-open gating P1-P7, Cash In/Out C1-C3), node `valor_agent_call.test.mjs` (9 passed — including **V2 "THE REPORTED BUG: old drawer agent squats the port"**).
- **Pass/Fail:** FAIL on any suite failure — do not ship, and do not start the manual matrix.

### H-2 — Manual smoke set (the 8 cases to re-run on every till after any agent change)
`A-01` → `B-01` → `B-03` → `B-06` → `B-08` → `C-03` → `C-08` → `D-01`. All eight must pass on the till itself before it goes back into service.

---

## 10. Status of the items this matrix was written against

The matrix was generated from an audit of the code **before** the last round of
fixes. Three of the four items it listed as "expected to fail" have since been
fixed, and their tests should now **pass**. Re-check them rather than skipping
them — they are the ones most likely to regress.

| Test | Was | Now |
|---|---|---|
| **A-13** | `Valor Agent.lnk` was created with no `$s.Arguments`, so `--printer` / `--drawer-pin 5` tuning was lost at the next reboot | **Fixed.** `Install-Startup.bat` passes anything typed after its name straight through to the agent *and* bakes it into the shortcut: `Install-Startup.bat --printer "TM-T88V" --drawer-pin 5`. A `--port` override is also picked up by the health check. **Test it by rebooting**, not just by reading the shortcut. |
| **C-07 / A-07** | `_publish_direct` created the audit row in state `sent` and nothing moved it on, so every failed attempt left a phantom transaction | **Fixed.** New route `/pos_valor/local/fail`, called from all three POS failure paths. It keeps the distinction that matters: a POS that never reached the agent ⇒ `error` (no money moved); an agent that talked to the terminal but got no usable answer ⇒ `timeout` (**outcome unknown, check the terminal**). It refuses to overwrite a row that already has a real outcome. |
| **G-04** | `CASH_DRAWER_USER_GUIDE.md` §4.3/§4.4 used a different path from the installer, so following both silently killed auto-start | **Fixed.** Both now use `%LOCALAPPDATA%\CashDrawerAgent\`, §4.4 refuses to build a shortcut to a missing file, and the verification step now says to reboot and confirm `/ping` rather than just checking the `.lnk` exists. |
| **G-03** | `.gitignore` excludes `agent/dist/valor-agent.exe` while its installer and readme are committed | **By design, now documented.** The `.exe` is an 8 MB build artifact kept out of a public repo. `agent/build-windows.bat` rebuilds it in one step on Windows and stamps the release zip with the version read out of `valor_agent.py`. A fresh clone must run that before deploying — see §2 of `DEPLOY_COUNTER_AGENTS.md`. |

### Still worth watching

Nothing below is a known defect; these are the places where a regression would
be least visible, so give them an extra look during the run.

- **The drawer reports success with the cable unplugged.** The kick goes to the
  printer, which accepts it whether or not a drawer is attached. No software can
  detect this — B-series tests must be confirmed by eye, not by the JSON.
- **Chrome Private Network Access.** `/ping` in a browser tab is a top-level
  navigation and is exempt; the HTTPS POS fetching loopback is not. A tab that
  works proves nothing about the POS. Test from the POS.
- **Two agents, one printer.** The unified agent serialises drawer kicks with
  its own lock, but a till running *both* agents has two processes writing to
  the same print queue. Prefer the unified layout.
