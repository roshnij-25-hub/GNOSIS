@echo off
REM ============================================================
REM  Gnosis backend - Windows run script
REM  Run this from anywhere; it cd's into backend/ itself.
REM ============================================================

cd /d "%~dp0"

echo.
echo === Gnosis Backend Setup ===
echo.

REM --- 1. Create the virtual environment if it doesn't exist yet ---
if not exist "venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo.
        echo ERROR: Could not create virtual environment. Is Python installed and on PATH?
        echo Check with: python --version
        pause
        exit /b 1
    )
)

REM --- 2. Activate it ---
call venv\Scripts\activate.bat

REM --- 3. Install dependencies (using "python -m pip" - more reliable on
REM        locked-down Windows machines than calling pip.exe directly) ---
echo.
echo Installing dependencies...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo ERROR: pip install failed. See the error above.
    pause
    exit /b 1
)

REM --- 4. Check for .env / API key ---
if not exist ".env" (
    echo.
    echo No .env file found - creating one from .env.example...
    copy .env.example .env >nul
    echo.
    echo IMPORTANT: Open backend\.env now and replace the placeholder with your
    echo real Groq API key, then re-run this script. Opening it in Notepad now...
    notepad .env
    echo.
    pause
)

REM --- 5. Run the server ---
echo.
echo Starting Gnosis backend on http://localhost:8000 ...
echo API docs available at http://localhost:8000/docs
echo Press CTRL+C to stop.
echo.
uvicorn app.main:app --reload --port 8000

pause
