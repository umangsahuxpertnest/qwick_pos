@echo off
REM ---------------------------------------------------------------
REM  Valor Agent - one-time setup for a counter PC.
REM  Double-click this file ONCE. It makes the agent start by itself
REM  every time this computer is switched on, then starts it now.
REM
REM  From version 1.7.0 this ONE program does two jobs:
REM     * talks to the Valor card terminal over USB, and
REM     * opens the cash drawer through the receipt printer.
REM  So the separate cash-drawer agent is no longer needed. Both used
REM  to listen on port 8090, only one program can own a port, and the
REM  loser died silently - which is why stopping the cash drawer was
REM  what made the card terminal start working.
REM  This script retires the old drawer agent for you.
REM ---------------------------------------------------------------
setlocal EnableExtensions
set "EXE=%~dp0valor-agent.exe"
set "PORT=8090"

REM Anything typed after this file's name is passed straight through to the
REM agent AND baked into the auto-start shortcut, so a fix survives a reboot.
REM Without this, support would set a till right with
REM     valor-agent.exe --printer "TM-T88V" --drawer-pin 5
REM confirm the drawer opens, leave -- and the next morning the Startup
REM shortcut would launch the bare .exe, auto-detect would pick the wrong
REM printer again, and nothing would record what had changed.
REM
REM   Install-Startup.bat --printer "TM-T88V" --drawer-pin 5
REM   Install-Startup.bat --port 8092
set "AGENTARGS=%*"
if defined AGENTARGS (
  echo Agent options: %AGENTARGS%
  echo These will be used now AND every time this PC starts.
  echo.
)

if not exist "%EXE%" (
  echo.
  echo  ERROR: valor-agent.exe was not found next to this file.
  echo  Keep both files together in the same folder and try again.
  echo.
  pause
  exit /b 1
)

REM --- Retire the old cash-drawer agent -----------------------------------
echo Checking for the old cash-drawer agent ...
set "OLDLNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\CashDrawerAgent.lnk"
if exist "%OLDLNK%" (
  echo   Found its auto-start entry. Disabling it - this agent does that job now.
  move /y "%OLDLNK%" "%OLDLNK%.disabled" >nul 2>&1
)
REM Stop it if it is running right now, otherwise it keeps port 8090 and THIS
REM agent cannot start.
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='powershell.exe'\" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like '*drawer-agent.ps1*' } | ForEach-Object { Write-Host '  Stopping the running cash-drawer agent...'; Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"

REM --- Stop any older copy of THIS agent ----------------------------------
echo Stopping any Valor agent that is already running ...
taskkill /IM valor-agent.exe /F >nul 2>&1

echo Creating a startup shortcut ...
powershell -NoProfile -Command ^
  "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup')+'\Valor Agent.lnk');" ^
  "$s.TargetPath='%EXE%'; $s.Arguments='%AGENTARGS%'; $s.WorkingDirectory='%~dp0'; $s.Description='Valor terminal + cash drawer bridge for the POS'; $s.Save()"

if errorlevel 1 (
  echo.
  echo  Could not create the shortcut. Ask your IT contact for help.
  pause
  exit /b 1
)

echo Starting the Valor Agent now ...
start "" "%EXE%" %AGENTARGS%

REM --- Prove it came up ----------------------------------------------------
REM Honour a --port override, otherwise the check would probe 8090 and report
REM failure for an agent that started perfectly well somewhere else. Done with
REM a regex rather than batch token-splitting: "tokens=2" would pick the second
REM word of the WHOLE option string, so --printer "TM-T88V" --port 8092 would
REM yield "TM-T88V" as the port number.
for /f "delims=" %%P in ('powershell -NoProfile -Command "$a=\"%AGENTARGS%\"; if ($a -match '--port\s+(\d+)') { $Matches[1] } else { '8090' }"') do set "PORT=%%P"
powershell -NoProfile -Command "Start-Sleep -Seconds 3"
set "OK=NO"
for /f "delims=" %%R in ('powershell -NoProfile -Command "try { $r = Invoke-WebRequest -Uri ('http://127.0.0.1:%PORT%/valor/ping') -UseBasicParsing -TimeoutSec 3 -ErrorAction Stop; $j = $r.Content ^| ConvertFrom-Json; if ($j.service -eq 'valor-agent') { $j.version } else { 'NO' } } catch { 'NO' }"') do set "OK=%%R"

echo.
if /i "%OK%"=="NO" (
  echo  ============================================================
  echo   The agent did NOT answer on port %PORT%.
  echo  ============================================================
  echo.
  echo   Look at the black agent window - it prints the exact reason,
  echo   including which other program is holding the port.
  echo.
  echo   If that window has already closed, open a command window here
  echo   and run:   valor-agent.exe
  echo   so you can read the message.
  echo.
) else (
  echo  Done. Version %OK% is running, and will start on its own the
  echo  next time this PC is switched on. Leave the small black window open.
  echo.
  echo  To check it any time, open a browser on this PC and go to:
  echo      http://localhost:%PORT%/valor/ping       ^(card terminal^)
  echo      http://localhost:%PORT%/drawer/printers  ^(cash drawer - check "selected"^)
  echo.
)
pause
