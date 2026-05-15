#!/bin/bash
# AHL Underwriting Engine — Launcher
# Double-click this file to start the server and open the app in your browser.

# Find the folder where this script lives
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

echo "============================================"
echo "  AHL Underwriting Engine"
echo "============================================"
echo ""

# Check and install Python dependencies
echo "Checking Python dependencies..."
pip3 install pdfplumber reportlab lxml python-docx 2>/dev/null || {
    echo "Trying with --user flag..."
    pip3 install --user pdfplumber reportlab lxml python-docx
}
echo ""
echo "Starting server..."
echo ""

python3 server.py
