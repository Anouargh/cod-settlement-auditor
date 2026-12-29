@echo off
setlocal
cd /d "%~dp0" || exit /b 1
where py >nul 2>nul
if errorlevel 1 (
  python scripts\local_ui.py --open
) else (
  py -3 scripts\local_ui.py --open
)
if errorlevel 1 pause
