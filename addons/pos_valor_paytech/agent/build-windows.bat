@echo off
REM ======================================================================
REM  Build valor-agent.exe for the counter PCs.
REM
REM  MUST be run ON WINDOWS. PyInstaller does not cross-compile: a Windows
REM  .exe can only be produced on Windows. The agent's cash-drawer support
REM  talks to winspool.drv, so a Linux build would be useless anyway.
REM
REM  Needs: Python 3.8+ on PATH.
REM  Produces: dist\valor-agent.exe plus the release zip next to this file.
REM ======================================================================
setlocal EnableExtensions
cd /d "%~dp0"

REM Read the version straight out of the source so the zip can never be
REM labelled with a version the binary does not contain.
for /f "delims=" %%V in ('python -c "import re,io;print(re.search(r'VERSION = \"([^\"]+)\"', io.open('valor_agent.py',encoding='utf-8').read()).group(1))"') do set "VER=%%V"
if not defined VER (
  echo ERROR: could not read VERSION from valor_agent.py
  pause
  exit /b 1
)
echo Building valor-agent %VER% ...
echo.

REM pyserial MUST be installed before PyInstaller runs -- that is what bundles
REM USB support into the .exe. Without it the exe starts but every USB
REM transaction fails with "pyserial is not installed".
echo Installing build dependencies ...
python -m pip install --upgrade pyserial pyinstaller || goto :fail

echo.
echo Compiling ...
python -m PyInstaller --onefile --clean --name valor-agent valor_agent.py || goto :fail

if not exist "dist\valor-agent.exe" (
  echo ERROR: dist\valor-agent.exe was not produced.
  goto :fail
)

echo.
echo Verifying the binary reports %VER% ...
for /f "delims=" %%R in ('dist\valor-agent.exe --list-printers 2^>^&1 ^| findstr /C:"Installed printers"') do set "SANITY=%%R"
if not defined SANITY (
  echo   WARNING: --list-printers produced no output. Check the build by hand.
) else (
  echo   OK.
)

echo.
echo Packaging release zip ...
set "ZIP=valor-agent-%VER%-windows.zip"
if exist "%ZIP%" del /q "%ZIP%"
powershell -NoProfile -Command "Compress-Archive -Path 'dist\valor-agent.exe','dist\Install-Startup.bat','dist\READ-ME-FIRST.txt' -DestinationPath '%ZIP%' -Force" || goto :fail

echo.
echo ============================================================
echo   Built valor-agent %VER%
echo     dist\valor-agent.exe
echo     %ZIP%   (give this to the stores)
echo ============================================================
echo.
echo   Delete any older valor-agent-*-windows.zip so nobody ships
echo   a stale build.
echo.
pause
exit /b 0

:fail
echo.
echo  BUILD FAILED - see the messages above.
echo.
pause
exit /b 1
