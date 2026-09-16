@echo off
cd /d "%~dp0"
python -c "import bs4" >nul 2>&1
if errorlevel 1 (
  echo Python and beautifulsoup4 are required. See docs/admin/README.md.
  pause
  exit /b 1
)
echo Open http://127.0.0.1:8765/admin in your browser.
echo Close this window or press Ctrl+C to stop the manager.
python scripts/admin_server.py --open
pause
