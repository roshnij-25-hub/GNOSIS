@echo off
REM ============================================================
REM  Gnosis - one-click run (Windows)
REM  Launches the backend and frontend each in their own window.
REM  First run will take longer (installing dependencies).
REM ============================================================

echo.
echo === Starting Gnosis ===
echo.
echo Opening two windows: one for the backend (port 8000),
echo one for the frontend (port 3000). Keep both open while you use the app.
echo.

start "Gnosis Backend" "%~dp0backend\run_backend.bat"
timeout /t 3 /nobreak >nul
start "Gnosis Frontend" "%~dp0frontend\run_frontend.bat"

echo.
echo Both windows are launching. Once the frontend window says
echo "ready", open http://localhost:3000 in your browser.
echo.
pause
