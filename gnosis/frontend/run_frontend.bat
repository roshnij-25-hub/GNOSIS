@echo off
REM ============================================================
REM  Gnosis frontend - Windows run script
REM  Run this from anywhere; it cd's into frontend/ itself.
REM ============================================================

cd /d "%~dp0"

echo.
echo === Gnosis Frontend Setup ===
echo.

REM --- 1. Check Node.js is available ---
where node >nul 2>nul
if errorlevel 1 (
    echo ERROR: Node.js not found on PATH. Install it from https://nodejs.org
    pause
    exit /b 1
)

REM --- 2. Install dependencies if not already installed ---
if not exist "node_modules" (
    echo Installing dependencies - this also fetches fonts from Google Fonts,
    echo so make sure you have normal internet access for this step...
    call npm install
    if errorlevel 1 (
        echo.
        echo ERROR: npm install failed. See the error above.
        pause
        exit /b 1
    )
)

REM --- 3. Run the dev server ---
echo.
echo Starting Gnosis frontend on http://localhost:3000 ...
echo Make sure the backend is already running on http://localhost:8000
echo Press CTRL+C to stop.
echo.
call npm run dev

pause
