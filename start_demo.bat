@echo off
title Donation Tracker - Final Review Server
cd /d "%~dp0"
echo ============================================================
echo   Donation Tracker - Web3 + AI Fraud Detection Platform
echo ============================================================
echo Checking port 8000...

for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000" ^| findstr "LISTENING"') do (
    echo Stopping previous server instance ^(PID %%a^)...
    taskkill /F /PID %%a >nul 2>&1
)

echo Starting FastAPI server with 500 Indian Bills AI Model...
echo Keep this window open while using the app.
echo.

start "" cmd /c "timeout /t 4 /nobreak >nul && (start chrome http://127.0.0.1:8000 || start http://127.0.0.1:8000)"
python -m uvicorn main:app --host 127.0.0.1 --port 8000
pause
