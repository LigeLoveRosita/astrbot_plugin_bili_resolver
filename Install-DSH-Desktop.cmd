@echo off
setlocal
cd /d "%~dp0"
if /i "%~1"=="--remove" goto remove
if exist ".venv\Scripts\python.exe" goto deps
where py >nul 2>nul
if errorlevel 1 (
  python -m venv .venv
) else (
  py -3 -m venv .venv
)
if errorlevel 1 goto fail
:deps
".venv\Scripts\python.exe" -m pip install -r requirements-bridge.txt || goto fail
".venv\Scripts\python.exe" test_bridge.py || goto fail
".venv\Scripts\python.exe" desktop_setup.py || goto fail
goto done
:remove
".venv\Scripts\python.exe" desktop_setup.py --remove || goto fail
:done
pause
exit /b 0
:fail
echo Setup failed. Check Python 3.10+ and DSH Desktop.
pause
exit /b 1
