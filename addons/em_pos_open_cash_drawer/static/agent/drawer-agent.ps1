# ======================================================================
#  Cash Drawer Agent (PowerShell, no install)
#  ---------------------------------------------------------------------
#  Replaces the flaky QwikPOS agent for opening the cash drawer.
#  Listens on http://localhost:8090/ and, on /open, sends the raw ESC/POS
#  drawer-kick (ESC p 0 t1 t2 = 1B 70 00 19 FA, connector PIN 2) straight
#  to the receipt printer via the Windows spooler -- the exact method that
#  was verified to open the drawer. Returns proper CORS headers so the
#  cloud POS (https) can call it from the browser.
#
#  Run:   powershell -ExecutionPolicy Bypass -File drawer-agent.ps1
#  Port 8090 is used so it can coexist with QwikPOS (8080).
#  To use PIN 5 instead of PIN 2, change 0x00 to 0x01 in $kick below.
# ======================================================================

# --- raw printing via the Windows spooler (winspool) ---
Add-Type @'
using System;
using System.Runtime.InteropServices;
public class RawPrint {
  [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Ansi)] public class DI { [MarshalAs(UnmanagedType.LPStr)] public string n; [MarshalAs(UnmanagedType.LPStr)] public string o; [MarshalAs(UnmanagedType.LPStr)] public string t; }
  [DllImport("winspool.Drv", EntryPoint="OpenPrinterA", SetLastError=true, CharSet=CharSet.Ansi)] static extern bool OpenPrinter(string s, out IntPtr h, IntPtr p);
  [DllImport("winspool.Drv", EntryPoint="ClosePrinter")] static extern bool ClosePrinter(IntPtr h);
  [DllImport("winspool.Drv", EntryPoint="StartDocPrinterA", CharSet=CharSet.Ansi)] static extern bool StartDoc(IntPtr h, int l, [In, MarshalAs(UnmanagedType.LPStruct)] DI di);
  [DllImport("winspool.Drv", EntryPoint="EndDocPrinter")] static extern bool EndDoc(IntPtr h);
  [DllImport("winspool.Drv", EntryPoint="StartPagePrinter")] static extern bool StartPage(IntPtr h);
  [DllImport("winspool.Drv", EntryPoint="EndPagePrinter")] static extern bool EndPage(IntPtr h);
  [DllImport("winspool.Drv", EntryPoint="WritePrinter")] static extern bool Write(IntPtr h, byte[] b, int n, out int w);
  public static bool Send(string name, byte[] b){
    IntPtr h; if(!OpenPrinter(name, out h, IntPtr.Zero)) return false;
    var di=new DI(); di.n="Drawer"; di.t="RAW";
    StartDoc(h,1,di); StartPage(h); int w; bool ok=Write(h,b,b.Length,out w);
    EndPage(h); EndDoc(h); ClosePrinter(h); return ok;
  }
}
'@

# ESC p 0 25 250  -> connector PIN 2. Use 0x01 for PIN 5.
$kick = [byte[]](0x1B,0x70,0x00,0x19,0xFA)

function Get-TargetPrinter {
    # Prefer an Epson / TM receipt printer; otherwise the Windows default.
    $p = Get-Printer | Where-Object { $_.Name -match 'EPSON|TM-T|Receipt' } | Select-Object -First 1
    if ($p) { return $p.Name }
    $def = (Get-CimInstance Win32_Printer -Filter "Default=True" -ErrorAction SilentlyContinue).Name
    return $def
}

$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add("http://localhost:8090/")
$listener.Prefixes.Add("http://127.0.0.1:8090/")
try { $listener.Start() } catch {
    Write-Host "Failed to bind http://localhost:8090/. Run once as Administrator:"
    Write-Host '  netsh http add urlacl url=http://localhost:8090/ user=Everyone'
    Write-Host '  netsh http add urlacl url=http://127.0.0.1:8090/ user=Everyone'
    throw
}
Write-Host "Cash-drawer agent listening on http://localhost:8090/  (Ctrl+C to stop)"

while ($listener.IsListening) {
    $ctx = $listener.GetContext()
    $req = $ctx.Request
    $res = $ctx.Response
    # Proper CORS on EVERY response (this is what QwikPOS got wrong).
    $res.Headers["Access-Control-Allow-Origin"]  = "*"
    $res.Headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    $res.Headers["Access-Control-Allow-Headers"] = "*"
    $res.Headers["Access-Control-Allow-Private-Network"] = "true"  # Win11 PNA

    if ($req.HttpMethod -eq "OPTIONS") {        # CORS preflight
        $res.StatusCode = 204; $res.Close(); continue
    }

    $body = '{"success": false, "message": "unknown route"}'
    if ($req.Url.AbsolutePath -eq "/open") {
        $printer = Get-TargetPrinter
        if ([string]::IsNullOrEmpty($printer)) {
            $body = '{"success": false, "message": "no printer found"}'
        } else {
            $ok = [RawPrint]::Send($printer, $kick)
            $body = '{"success": ' + ($ok.ToString().ToLower()) + ', "printer": "' + $printer + '"}'
        }
    }
    $buf = [System.Text.Encoding]::UTF8.GetBytes($body)
    $res.ContentType = "application/json"
    $res.ContentLength64 = $buf.Length
    $res.OutputStream.Write($buf, 0, $buf.Length)
    $res.Close()
}
