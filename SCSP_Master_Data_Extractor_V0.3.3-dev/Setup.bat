@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PIP_CACHE_DIR=%CD%\cache\pip"
set "TEMP=%CD%\cache\temp"
set "TMP=%TEMP%"
if not exist "%TEMP%" mkdir "%TEMP%"
if exist ".venv\Scripts\python.exe" goto install
if exist "runtime\python.exe" (
  "runtime\python.exe" -m venv .venv
) else (
  py -3.14 -m venv .venv
)
if errorlevel 1 goto fail
:install
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -c "import tkinter,cryptography,lz4.frame"
if errorlevel 1 goto fail
exit /b 0
:fail
echo Setup failed. Install full Python 3.14 x64 with Tcl/Tk, then retry.
pause
exit /b 1
