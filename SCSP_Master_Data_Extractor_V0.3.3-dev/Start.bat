@echo off
setlocal
cd /d "%~dp0"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" call Setup.bat
if errorlevel 1 goto fail
".venv\Scripts\python.exe" app.py %*
if errorlevel 1 goto fail
exit /b 0
:fail
echo Startup failed. Check the messages above.
pause
exit /b 1
