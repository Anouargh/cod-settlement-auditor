@echo off
setlocal
cd /d "%~dp0" || exit /b 1
py -3 -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
  py -3 scripts\local_ui.py --open
  goto done
)
python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
  python scripts\local_ui.py --open
  goto done
)
echo This source edition needs Python 3.10 or newer.
echo Ask for the portable Windows folder or install Python from:
echo https://www.python.org/downloads/windows/
echo Then open Start.cmd again.
pause
exit /b 1
:done
if errorlevel 1 pause
