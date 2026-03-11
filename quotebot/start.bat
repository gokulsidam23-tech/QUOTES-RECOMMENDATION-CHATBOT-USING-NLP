@echo off
echo ============================================
echo   QuoteBot - NLP Quote Recommendation Bot
echo ============================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.9+ from https://python.org
    pause
    exit /b 1
)

REM Install dependencies if needed
echo [1/3] Checking dependencies...
pip show flask >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install dependencies.
        pause
        exit /b 1
    )
)

echo [2/3] Starting QuoteBot NLP server on port 5005...
start /B python app.py

echo [3/3] Opening frontend in browser...
timeout /t 2 /nobreak >nul
start "" "frontend\index.html"

echo.
echo =============================================
echo   QuoteBot is running!
echo   Server:   http://localhost:5005
echo   Frontend: frontend/index.html
echo   Press Ctrl+C to stop
echo =============================================
echo.

REM Keep window open
pause
