@echo off
REM Web Chess - Quick Start Script for Windows

echo.
echo ************************************************************
echo   WEB CHESS - Local Browser Chess Game
echo ************************************************************
echo.

REM Check if virtual environment exists
if not exist "venv" (
    echo [*] Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo [!] Failed to create virtual environment
        echo [!] Make sure Python is installed and in PATH
        pause
        exit /b 1
    )
)

REM Activate virtual environment
echo [*] Activating virtual environment...
call venv\Scripts\activate.bat

REM Check if requirements are installed
pip show flask >nul 2>&1
if errorlevel 1 (
    echo [*] Installing dependencies...
    pip install -r requirements.txt
)

echo.
echo [*] Starting Chess Server...
echo.
echo 🌐 Open your browser and go to: http://localhost:5000
echo.
echo [*] Press Ctrl+C to stop the server
echo.

REM Run the Flask app
python app.py
