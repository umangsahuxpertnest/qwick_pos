# -*- coding: utf-8 -*-

from odoo import http
from odoo.http import request

# Public URL of the bundled PowerShell cash-drawer agent. Odoo serves any file
# under a module's /static/ folder automatically. (It lives outside static/src/,
# so it is NOT pulled into the POS asset bundle.)
AGENT_PS1_PATH = '/em_pos_open_cash_drawer/static/agent/drawer-agent.ps1'

# One-click Windows installer, generated on the fly so the correct server URL is
# baked in. Non-admin friendly:
#   * downloads drawer-agent.ps1 into %LOCALAPPDATA%,
#   * registers a Startup shortcut (hidden PowerShell) so it auto-runs at login,
#   * launches it immediately (listens on http://localhost:8090).
# No firewall rule is needed: Windows Firewall never filters loopback traffic.
# TLS 1.2 is forced so the download works on older Windows too.
#
# Prerequisite (manual, one-time per PC): the receipt printer (Epson TM-T88,
# EPSON Advanced Printer Driver 4) must be installed and set as default -- the
# agent kicks the drawer through it.
INSTALLER_BAT = r'''@echo off
setlocal
set "DIR=%LOCALAPPDATA%\CashDrawerAgent"
set "PS1=%DIR%\drawer-agent.ps1"

echo ============================================================
echo   Cash Drawer Agent - one-time setup
echo ============================================================
if not exist "%DIR%" mkdir "%DIR%"

echo Downloading cash-drawer agent...
powershell -NoProfile -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '{ps1_url}' -OutFile '%PS1%' -UseBasicParsing"
if not exist "%PS1%" ( echo. & echo Download FAILED - check the internet connection. & pause & exit /b 1 )

echo Enabling auto-start...
powershell -NoProfile -Command "$ws=New-Object -ComObject WScript.Shell; $lnk=$ws.CreateShortcut([Environment]::GetFolderPath('Startup')+'\CashDrawerAgent.lnk'); $lnk.TargetPath='powershell.exe'; $lnk.Arguments='-ExecutionPolicy Bypass -WindowStyle Hidden -File \"%PS1%\"'; $lnk.Save()"

echo Starting agent...
start "" powershell.exe -ExecutionPolicy Bypass -WindowStyle Hidden -File "%PS1%"

echo.
echo Done. The cash-drawer agent is installed and running (port 8090).
echo Make sure the Epson receipt printer is installed and set as default.
echo You can close this window and click "Open Cash Drawer" in the POS.
pause
'''


class CashDrawerAgentController(http.Controller):

    @http.route('/cash_drawer/agent/installer.bat', type='http', auth='user')
    def installer(self, **kwargs):
        """Serve the one-click installer with this server's URL baked in."""
        base_url = request.httprequest.host_url.rstrip('/')
        content = INSTALLER_BAT.format(ps1_url=base_url + AGENT_PS1_PATH)
        # Batch files expect CRLF line endings.
        content = content.replace('\n', '\r\n')
        return request.make_response(content, headers=[
            ('Content-Type', 'application/octet-stream'),
            ('Content-Disposition',
             'attachment; filename="install-cash-drawer-agent.bat"'),
        ])
