@echo off
REM ---------------------------------------------------------------
REM  Valor Agent - one-time setup for a counter PC.
REM  Double-click this file ONCE. It makes the agent start by itself
REM  every time this computer is switched on, then starts it now.
REM ---------------------------------------------------------------
setlocal
set "EXE=%~dp0valor-agent.exe"

if not exist "%EXE%" (
  echo.
  echo  ERROR: valor-agent.exe was not found next to this file.
  echo  Keep both files together in the same folder and try again.
  echo.
  pause
  exit /b 1
)

echo Creating a startup shortcut...
powershell -NoProfile -Command ^
  "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup')+'\Valor Agent.lnk');" ^
  "$s.TargetPath='%EXE%'; $s.WorkingDirectory='%~dp0'; $s.Description='Valor terminal bridge for the POS'; $s.Save()"

if errorlevel 1 (
  echo.
  echo  Could not create the shortcut. Ask your IT contact for help.
  pause
  exit /b 1
)

echo Starting the Valor Agent now...
start "" "%EXE%"

echo.
echo  Done. A small black window has opened - leave it running.
echo  It will start on its own the next time this PC is switched on.
echo.
echo  To check it is working, open a browser and go to:
echo      http://localhost:8090/valor/ping
echo.
pause
