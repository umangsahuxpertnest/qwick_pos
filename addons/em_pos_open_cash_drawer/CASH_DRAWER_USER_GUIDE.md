# Open Cash Drawer — Complete Setup & User Guide

**Module:** `em_pos_open_cash_drawer` (Odoo 18 Point of Sale)
**Deployment:** Multi-store SaaS (cloud Odoo) + Windows counter PCs + USB ESC/POS receipt printer
**Goal:** A one-click **"Open Cash Drawer"** button in the POS that opens the cash drawer **paperlessly** (no receipt, no slip).

---

## 1. How it works (read this first)

A web browser **cannot** talk to a USB device, and the Odoo server is in the **cloud** — so it cannot reach a printer at the store. Therefore a tiny **agent** runs on each counter PC. The POS button calls that agent on `localhost`, and the agent sends the ESC/POS **drawer-kick** to the receipt printer, which opens the drawer.

```
  Cloud Odoo (https://<your-domain>)  ── serves the POS page ──►  Browser on Counter PC
                                                                       │
                                              GET http://localhost:8090/open
                                                                       │ (stays on this PC)
                                                                       ▼
                                          Cash-Drawer Agent (drawer-agent.ps1)
                                                                       │ raw ESC/POS kick
                                                                       ▼
                                          USB Receipt Printer ──► Cash Drawer opens
```

Because the call goes to the counter's **own** localhost, **each PC opens its own drawer** — there is nothing per-store or per-account to configure in Odoo.

**Two pieces must be in place on every counter:**
1. The **receipt printer** installed in Windows (drawer wired to its DK port).
2. The **cash-drawer agent** running (auto-started).

---

## 2. Components

| Component | Where it lives | Purpose |
|-----------|----------------|---------|
| Odoo module `em_pos_open_cash_drawer` | Cloud Odoo server (addons path) | Adds the button + settings; serves the agent + installer |
| `drawer-agent.ps1` | Each counter PC | Listens on `http://localhost:8090`, opens the drawer via raw ESC/POS |
| Receipt printer (Epson TM-T88 / ESC-POS) | Each counter PC (USB) | Sends the kick to the drawer |
| Cash drawer | Wired to the printer's DK/RJ11 port | The thing that opens |

**Ports:** the agent uses **8090** (8080 is avoided so it can coexist with other agents).

---

## 3. Server side — Odoo (do once, covers all stores)

> Do this on the Odoo server. For SaaS, also install in the **tenant template** DB so new stores inherit it.

### 3.1 Install the module
1. Copy the `em_pos_open_cash_drawer/` folder into the server's addons path, e.g.:
   `/opt/odoo/odoo-18-saas-webkul/common-addons_v18/em_pos_open_cash_drawer/`
   **Include the whole `static/agent/` folder** (it holds `drawer-agent.ps1`).
2. Install/upgrade it in each store database:
   ```bash
   odoo -d <STORE_DB> -u em_pos_open_cash_drawer --no-http --stop-after-init
   ```
3. Regenerate the web assets for that DB (so the new JS loads):
   ```bash
   psql -U odoo -d <STORE_DB> -c "DELETE FROM ir_attachment WHERE url LIKE '/web/assets/%' OR name LIKE '%.assets_%';"
   ```
4. If you changed Python/controllers, **restart Odoo** so the routes register.

### 3.2 Loop for all tenant databases (SaaS)
```bash
WEB=<web_container_or_host>; DB=<db_container_or_host>
for d in $(psql -U odoo -h $DB -d postgres -tAc \
  "SELECT datname FROM pg_database WHERE datistemplate=false AND datname NOT IN ('postgres')"); do
  echo "== $d =="
  odoo -d "$d" -u em_pos_open_cash_drawer --no-http --stop-after-init
  psql -U odoo -h $DB -d "$d" -c "DELETE FROM ir_attachment WHERE url LIKE '/web/assets/%' OR name LIKE '%.assets_%';"
done
# restart Odoo afterwards
```

### 3.3 Configure each POS
In Odoo: **Settings → Point of Sale → Connected Devices → Open Cash Drawer**
- ✅ **Open Cash Drawer** — enabled (shows the button)
- **Cash Drawer Agent URL** — leave **EMPTY** (empty = `http://localhost:8090/open`).
  Only fill it if the agent uses a different local port (e.g. `http://localhost:9999/open`).
  **Never** put the cloud domain here.

---

## 4. Counter PC side (do once per Windows PC)

### 4.1 Install the receipt printer
1. Plug the **Epson TM-T88 (or other ESC/POS receipt printer)** into the PC via USB and power it on.
2. Install the driver: **EPSON Advanced Printer Driver 4 (English model)** — APD4.
3. Set the printer as the **Windows default printer**
   (Settings → Bluetooth & devices → Printers → select it → *Set as default*).
4. Verify in PowerShell — it should appear and be Ready:
   ```powershell
   Get-Printer | Format-Table Name, PrinterStatus, PortName
   ```
   You should see e.g. `EPSON TM-T88IV Receipt   Normal   ESDPRT001`.

### 4.2 Install + start the agent (the easy way)
1. In the POS, click **Open Cash Drawer**. Since no agent is running yet, a notice appears with a **"Set up cash drawer"** button.
2. Click it → it downloads **`install-cash-drawer-agent.bat`** → **run it**.
   - If Windows SmartScreen warns: **More info → Run anyway**.
   - The installer downloads `drawer-agent.ps1`, sets it to **auto-start**, and launches it.
3. Click **Open Cash Drawer** again → the drawer opens.

### 4.3 Install + start the agent (manual way)
If you prefer to do it by hand:
```powershell
# download the agent from your Odoo server
$p = "$env:LOCALAPPDATA\drawer-agent.ps1"
Invoke-WebRequest "https://<your-domain>/em_pos_open_cash_drawer/static/agent/drawer-agent.ps1" -OutFile $p -UseBasicParsing
# run it (leave the window open, or set auto-start below)
powershell -ExecutionPolicy Bypass -File $p
```
It should print: `Cash-drawer agent listening on http://localhost:8090/`.

### 4.4 Auto-start the agent (survives reboot)
Run once in PowerShell (no admin needed):
```powershell
$ps1 = "$env:LOCALAPPDATA\drawer-agent.ps1"
$ws  = New-Object -ComObject WScript.Shell
$lnk = $ws.CreateShortcut([Environment]::GetFolderPath('Startup') + '\CashDrawerAgent.lnk')
$lnk.TargetPath = "powershell.exe"
$lnk.Arguments  = "-ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ps1`""
$lnk.Save()
```
Verify: **Win + R** → `shell:startup` → you should see **CashDrawerAgent.lnk**.

---

## 5. Test / verify

| Test | Command / action (on the counter PC) | Expected |
|------|--------------------------------------|----------|
| Printer installed | `Get-Printer` | Epson listed, status `Normal` |
| Agent running | `curl.exe -i http://localhost:8090/open` | Drawer opens; `{"success": true, "printer": "..."}` |
| POS button | Click **Open Cash Drawer** in POS | Drawer opens; "Cash drawer opened" toast |
| Raw printer test (no agent) | PowerShell raw kick (see §7) | Drawer opens — confirms printer + pin |

---

## 6. Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| **"Cash drawer agent not running"** in POS | Agent not started on this PC | Start `drawer-agent.ps1` (§4.2/4.3); set auto-start (§4.4) |
| Button calls `https://<domain>/open` (404) in console | Agent URL set to the cloud domain | Clear the **Cash Drawer Agent URL** field (empty) + Save + hard-refresh |
| `curl ... :8090/open` → **HTTP 411 Length Required** | A bodyless **POST** hit Windows HTTP.SYS | Use **GET** (`curl.exe -i http://localhost:8090/open`); the POS uses GET |
| Agent says `success:true`/`Opened` but **drawer doesn't move** | Agent targeting wrong printer (e.g. OneNote/PDF) | Set the **Epson as default**; remove virtual printers; ensure name has EPSON/TM-T/Receipt |
| `Get-Printer` shows only **PDF / OneNote** | Receipt printer not installed | Install **APD4** + connect the Epson (§4.1) |
| Drawer doesn't open on **pin 2** | Drawer wired to **pin 5** | Edit `drawer-agent.ps1`: change `0x00` → `0x01` in `$kick` |
| Agent fails to bind `:8090` ("Access denied") | URL ACL needed | Run PowerShell **as Admin** once: `netsh http add urlacl url=http://localhost:8090/ user=Everyone` |
| Red **CORS** error in console but drawer opens | Harmless if using the new agent | New agent returns proper CORS; if you still see it, you're hitting the old QwikPOS (8080) — confirm the module points to **8090** |
| White screen in Odoo after a server change | Compiled assets wiped (filestore) | `DELETE FROM ir_attachment WHERE url LIKE '/web/assets/%' OR name LIKE '%.assets_%';` then reload |

---

## 7. Technical reference

**Drawer-kick command (ESC/POS):** `ESC p m t1 t2`
- Pin 2: `1B 70 00 19 FA`
- Pin 5: `1B 70 01 19 FA`

**Agent API (`drawer-agent.ps1`):**
- `GET  http://localhost:8090/open` → kicks the drawer, returns `{"success": true, "printer": "<name>"}`
- Returns CORS headers: `Access-Control-Allow-Origin: *`, `Access-Control-Allow-Private-Network: true`
- Targets a printer named EPSON/TM-T/Receipt, else the Windows default printer.

**Raw printer test (bypass the agent, confirm printer + pin):**
```powershell
$printer = "EPSON TM-T88IV Receipt"
Add-Type @'
using System; using System.Runtime.InteropServices;
public class Raw {
 [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Ansi)] public class DI { [MarshalAs(UnmanagedType.LPStr)] public string n; [MarshalAs(UnmanagedType.LPStr)] public string o; [MarshalAs(UnmanagedType.LPStr)] public string t; }
 [DllImport("winspool.Drv", EntryPoint="OpenPrinterA", SetLastError=true, CharSet=CharSet.Ansi)] static extern bool OpenPrinter(string s, out IntPtr h, IntPtr p);
 [DllImport("winspool.Drv", EntryPoint="ClosePrinter")] static extern bool ClosePrinter(IntPtr h);
 [DllImport("winspool.Drv", EntryPoint="StartDocPrinterA", CharSet=CharSet.Ansi)] static extern bool StartDoc(IntPtr h, int l, [In, MarshalAs(UnmanagedType.LPStruct)] DI di);
 [DllImport("winspool.Drv", EntryPoint="EndDocPrinter")] static extern bool EndDoc(IntPtr h);
 [DllImport("winspool.Drv", EntryPoint="StartPagePrinter")] static extern bool StartPage(IntPtr h);
 [DllImport("winspool.Drv", EntryPoint="EndPagePrinter")] static extern bool EndPage(IntPtr h);
 [DllImport("winspool.Drv", EntryPoint="WritePrinter")] static extern bool Write(IntPtr h, byte[] b, int n, out int w);
 public static string Send(string name, byte[] b){ IntPtr h; if(!OpenPrinter(name, out h, IntPtr.Zero)) return "FAILED "+Marshal.GetLastWin32Error(); var di=new DI(); di.n="Drawer"; di.t="RAW"; StartDoc(h,1,di); StartPage(h); int w; Write(h,b,b.Length,out w); EndPage(h); EndDoc(h); ClosePrinter(h); return "sent"; }
}
'@
[Raw]::Send($printer, [byte[]](0x1B,0x70,0x00,0x19,0xFA))   # pin 2
```

---

## 8. New counter — quick recipe (the short version)

1. Connect the **Epson** + install **APD4** + set it **default**.
2. POS → **Open Cash Drawer** → **Set up cash drawer** → run the installer (auto-starts the agent).
3. Click **Open Cash Drawer** → drawer opens. ✅

## 9. New store (SaaS) — quick recipe

1. Module is in the tenant template → new store DB already has it (else `-u` it + regen assets).
2. Settings → Point of Sale → **Open Cash Drawer** on, Agent URL empty.
3. Do the per-counter recipe (§8) on each PC.

---

*Works with any ESC/POS receipt printer that has a cash-drawer (DK) port — Epson and compatible clones. A regular office/inkjet/laser printer has no drawer port and cannot be used.*
