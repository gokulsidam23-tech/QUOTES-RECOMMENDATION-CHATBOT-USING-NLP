#!/bin/bash
# QuoteBot Startup Script (Linux / macOS)

echo "============================================"
echo "  QuoteBot — NLP Quote Recommendation Bot"
echo "============================================"
echo ""

# Check Python
if ! command -v python3 &>/dev/null; then
    echo "[ERROR] Python3 not found. Install it with your package manager."
    exit 1
fi

# Install dependencies
echo "[1/3] Checking dependencies..."
pip3 show flask &>/dev/null || pip3 install -r requirements.txt

# Start server
echo "[2/3] Starting QuoteBot server on port 5005..."
python3 app.py &
SERVER_PID=$!
sleep 1

# Open browser
echo "[3/3] Opening frontend..."
if command -v xdg-open &>/dev/null; then
    xdg-open frontend/index.html
elif command -v open &>/dev/null; then
    open frontend/index.html
else
    echo "Open frontend/index.html in your browser manually."
fi

echo ""
echo "============================================"
echo "  Server running (PID $SERVER_PID)"
echo "  http://localhost:5005"
echo "  Press Ctrl+C to stop"
echo "============================================"

wait $SERVER_PID
