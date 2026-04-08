#!/bin/bash
# POLYREC Bot Control Script
# Usage: ./bot_control.sh [start|stop|restart|status|logs]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BOT_NAME="polyrec_real.py"
LOG_FILE="$SCRIPT_DIR/polyrec_real_live.log"

case "${1:-status}" in
    start)
        echo "🚀 Starting POLYREC bot..."
        cd "$SCRIPT_DIR"
        set -a && source .env && set +a
        nohup python3 polyrec_real.py > "$LOG_FILE" 2>&1 &
        sleep 2
        if pgrep -f "$BOT_NAME" > /dev/null; then
            PID=$(pgrep -f "$BOT_NAME")
            echo "✅ Bot started (PID: $PID)"
        else
            echo "❌ Failed to start bot"
            exit 1
        fi
        ;;
    
    stop)
        echo "🛑 Stopping POLYREC bot..."
        pkill -f "$BOT_NAME"
        sleep 1
        if pgrep -f "$BOT_NAME" > /dev/null; then
            echo "❌ Failed to stop bot (trying force kill)"
            pkill -9 -f "$BOT_NAME"
        else
            echo "✅ Bot stopped"
        fi
        ;;
    
    restart)
        echo "🔄 Restarting POLYREC bot..."
        $0 stop
        sleep 2
        $0 start
        ;;
    
    status)
        if pgrep -f "$BOT_NAME" > /dev/null; then
            PID=$(pgrep -f "$BOT_NAME")
            echo "✅ Bot is running (PID: $PID)"
            echo ""
            echo "📊 Latest logs:"
            tail -10 "$LOG_FILE"
        else
            echo "❌ Bot is not running"
            exit 1
        fi
        ;;
    
    logs)
        echo "📊 POLYREC Trading Logs (live):"
        tail -f "$LOG_FILE"
        ;;
    
    monitor-start)
        echo "📡 Starting POLYREC monitor..."
        cd "$SCRIPT_DIR"
        set -a && source .env && set +a
        nohup python3 polyrec_monitor.py > polyrec_monitor.log 2>&1 &
        sleep 1
        if pgrep -f "polyrec_monitor.py" > /dev/null; then
            MONITOR_PID=$(pgrep -f "polyrec_monitor.py")
            echo "✅ Monitor started (PID: $MONITOR_PID)"
        else
            echo "❌ Failed to start monitor"
            exit 1
        fi
        ;;
    
    monitor-stop)
        echo "🛑 Stopping POLYREC monitor..."
        pkill -f "polyrec_monitor.py"
        sleep 1
        if pgrep -f "polyrec_monitor.py" > /dev/null; then
            echo "❌ Failed to stop monitor"
            pkill -9 -f "polyrec_monitor.py"
        else
            echo "✅ Monitor stopped"
        fi
        ;;
    
    monitor-status)
        if pgrep -f "polyrec_monitor.py" > /dev/null; then
            MONITOR_PID=$(pgrep -f "polyrec_monitor.py")
            echo "✅ Monitor is running (PID: $MONITOR_PID)"
            echo ""
            echo "📋 Monitor logs:"
            tail -15 "$SCRIPT_DIR/polyrec_monitor.log" 2>/dev/null || echo "No logs yet"
        else
            echo "❌ Monitor is not running"
            exit 1
        fi
        ;;
    
    *)
        echo "Usage: $0 {start|stop|restart|status|logs|monitor-start|monitor-stop|monitor-status}"
        echo ""
        echo "Bot Control:"
        echo "  start              - Start trading bot"
        echo "  stop               - Stop trading bot"
        echo "  restart            - Restart trading bot"
        echo "  status             - Check bot status"
        echo "  logs               - Watch logs (live)"
        echo ""
        echo "Monitor Control (notifications & watchdog):"
        echo "  monitor-start      - Start monitoring daemon"
        echo "  monitor-stop       - Stop monitoring daemon"
        echo "  monitor-status     - Check monitor status"
        exit 1
        ;;
esac
