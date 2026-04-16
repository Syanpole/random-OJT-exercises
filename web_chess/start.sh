#!/bin/bash

# Web Chess - Quick Start Script for Mac/Linux

echo ""
echo "************************************************************"
echo "  WEB CHESS - Local Browser Chess Game"
echo "************************************************************"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "[*] Creating virtual environment..."
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "[!] Failed to create virtual environment"
        echo "[!] Make sure Python 3 is installed"
        exit 1
    fi
fi

# Activate virtual environment
echo "[*] Activating virtual environment..."
source venv/bin/activate

# Check if requirements are installed
if ! pip show flask > /dev/null 2>&1; then
    echo "[*] Installing dependencies..."
    pip install -r requirements.txt
fi

echo ""
echo "[*] Starting Chess Server..."
echo ""
echo "🌐 Open your browser and go to: http://localhost:5000"
echo ""
echo "[*] Press Ctrl+C to stop the server"
echo ""

# Run the Flask app
python app.py
