@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python desktop_setup.py %1
) else (
  py -3 desktop_setup.py %1
)
if errorlevel 1 echo Installation failed. Check Python 3.10+ and DSH Desktop.
pause
