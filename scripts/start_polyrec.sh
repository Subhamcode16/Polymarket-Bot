#!/bin/bash
# POLYREC REAL POLYMARKET TRADING - Background startup script
# Exports Polymarket credentials and starts bot in background with nohup

set -a
cd /home/node/.openclaw/workspace/projects/polymarket-trading

# Load environment variables from .env file
if [ ! -f .env ]; then
    echo "❌ .env file not found in $(pwd)"
    exit 1
fi

# Export all vars from .env
export $(cat .env | grep -v '#' | xargs)

# Verify credentials are loaded
if [ -z "$POLY_PRIVATE_KEY" ] || [ -z "$POLY_SAFE_ADDRESS" ]; then
    echo "❌ Missing Polymarket credentials in .env"
    exit 1
fi

# Kill any existing process
pkill -f "python3 polyrec_real.py" 2>/dev/null || true
sleep 1

# Start bot in background with nohup
echo "🚀 Starting POLYREC REAL POLYMARKET TRADING..."
nohup python3 polyrec_real.py > polyrec_real_live.log 2>&1 &
BOT_PID=$!

sleep 2

# Verify it started
if ps -p $BOT_PID > /dev/null; then
    echo "✅ Bot started successfully (PID: $BOT_PID)"
    echo "📊 Logs: tail -f polyrec_real_live.log"
else
    echo "❌ Failed to start bot. Check logs:"
    tail -20 polyrec_real_live.log
    exit 1
fi
