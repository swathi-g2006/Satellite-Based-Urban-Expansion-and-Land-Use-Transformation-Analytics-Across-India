@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.12 and try again.
  pause
  exit /b 1
)
echo Open http://127.0.0.1:8770/ in your browser.
echo Keep this window open while using the dashboard.
python phase_06\serve_dashboard.py --port 8770
echo.
echo The dashboard server has stopped.
pause
