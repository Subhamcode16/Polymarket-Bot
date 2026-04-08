#!/usr/bin/env python3
"""
POLYREC MONITOR & ALERT SYSTEM
- Watches for market detection and trade execution
- Sends Telegram notifications for key events
- Implements watchdog: pauses bot if no markets found for extended duration
- Recommends improvement strategies if bot stalls
"""

import json
import os
import time
import logging
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
import re

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [POLYREC_MONITOR] - %(levelname)s - %(message)s'
)
logger = logging.getLogger('PolyrRecMonitor')

PROJECT_DIR = Path('/home/node/.openclaw/workspace/projects/polymarket-trading')
LOG_FILE = PROJECT_DIR / 'polyrec_real_live.log'
BOT_PID_FILE = PROJECT_DIR / '.bot_pid'
TRADE_LOG_FILE = PROJECT_DIR / 'LIVE_TRADES.jsonl'
MONITOR_STATE_FILE = PROJECT_DIR / '.monitor_state.json'

# Telegram settings
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '')

# Watchdog settings
NO_MARKETS_TIMEOUT_MINUTES = 30  # Pause if no markets for 30+ minutes
MARKET_DETECTION_TIMEOUT = 60    # Check for markets every 60 seconds


def send_telegram_notification(message: str, include_logs: bool = False) -> bool:
    """Send notification via Telegram"""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        logger.warning("⚠️ Telegram credentials not configured. Skipping notification.")
        return False
    
    try:
        import requests
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        
        full_message = message
        if include_logs and LOG_FILE.exists():
            # Append last 20 lines of log
            with open(LOG_FILE, 'r') as f:
                lines = f.readlines()[-20:]
                full_message += "\n\n📋 Recent logs:\n" + ''.join(lines[-10:])
        
        payload = {
            'chat_id': TELEGRAM_CHAT_ID,
            'text': full_message,
            'parse_mode': 'HTML'
        }
        
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            logger.info(f"✅ Telegram notification sent")
            return True
        else:
            logger.warning(f"⚠️ Telegram API error: {response.status_code}")
            return False
    except Exception as e:
        logger.warning(f"⚠️ Could not send Telegram notification: {e}")
        return False


def get_bot_pid() -> int:
    """Get running bot PID"""
    try:
        result = subprocess.run(
            ['pgrep', '-f', 'python3 polyrec_real.py'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.stdout.strip():
            return int(result.stdout.strip().split('\n')[0])
    except:
        pass
    return None


def is_bot_running() -> bool:
    """Check if bot process is alive"""
    pid = get_bot_pid()
    return pid is not None


def parse_log_state() -> dict:
    """Parse last log entry to determine current bot state"""
    state = {
        'last_check_time': None,
        'markets_found': 0,
        'last_trade_time': None,
        'last_market_detection': None,
        'no_markets_duration_minutes': 0,
        'status': 'unknown'
    }
    
    if not LOG_FILE.exists():
        return state
    
    try:
        with open(LOG_FILE, 'r') as f:
            lines = f.readlines()
        
        # Parse recent logs
        for line in reversed(lines[-100:]):  # Check last 100 lines
            if 'Found 0 active' in line:
                # Extract timestamp
                match = re.search(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})', line)
                if match:
                    state['last_check_time'] = match.group(1)
                    state['status'] = 'no_markets'
                    break
            elif 'Found ' in line and 'active, tradeable' in line:
                match = re.search(r'Found (\d+) active', line)
                if match:
                    state['markets_found'] = int(match.group(1))
                    state['status'] = 'markets_found'
                    state['last_market_detection'] = datetime.utcnow()
                    break
            elif 'Order placed:' in line or '✅ Order placed' in line:
                match = re.search(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})', line)
                if match:
                    state['last_trade_time'] = match.group(1)
        
        # Calculate no-markets duration
        if state['status'] == 'no_markets' and state['last_check_time']:
            try:
                last_check = datetime.strptime(state['last_check_time'], '%Y-%m-%d %H:%M:%S')
                duration = datetime.utcnow() - last_check
                state['no_markets_duration_minutes'] = int(duration.total_seconds() / 60)
            except:
                pass
    
    except Exception as e:
        logger.warning(f"⚠️ Could not parse logs: {e}")
    
    return state


def load_monitor_state() -> dict:
    """Load persistent monitor state"""
    if MONITOR_STATE_FILE.exists():
        try:
            with open(MONITOR_STATE_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return {
        'last_market_notification': None,
        'last_pause_warning': None,
        'pause_initiated': False,
        'improvement_strategies_sent': False
    }


def save_monitor_state(state: dict):
    """Save persistent monitor state"""
    try:
        with open(MONITOR_STATE_FILE, 'w') as f:
            json.dump(state, f, indent=2)
    except Exception as e:
        logger.warning(f"⚠️ Could not save monitor state: {e}")


def pause_bot():
    """Pause bot gracefully"""
    logger.warning("⏸️ Initiating bot pause due to extended no-markets condition...")
    try:
        subprocess.run(['pkill', '-f', 'python3 polyrec_real.py'], timeout=5)
        logger.info("✅ Bot paused successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Failed to pause bot: {e}")
        return False


def generate_improvement_strategies() -> str:
    """Generate recommended improvement strategies"""
    strategies = """
<b>🔧 RECOMMENDED IMPROVEMENT STRATEGIES</b>

The bot paused due to extended market unavailability. Here are optimization strategies:

<b>1️⃣ Market Filter Analysis</b>
   • Check if volume/liquidity thresholds are too strict
   • Current filter: Only markets with good liquidity
   • Recommendation: Relax volume minimums to 20-50% of current

<b>2️⃣ Market Types Expansion</b>
   • Currently filtering: Event markets only
   • Expand to: Sports, politics, crypto price markets
   • New markets appear every 2-4 hours in these categories

<b>3️⃣ Time-Based Scheduling</b>
   • Polymarket peak liquidity: 2-10 PM UTC (US trading hours)
   • Current time strategy: Continuous monitoring
   • Recommendation: Reduce sampling frequency during off-hours

<b>4️⃣ Confidence Score Calibration</b>
   • Bot requires 7+ confidence minimum
   • Many markets available at 5-6 confidence
   • Recommendation: Reduce minimum to 6.0 with tighter stop-loss

<b>5️⃣ API Health Check</b>
   • 403 error on balance check indicates auth issue
   • Market fetching working but filtering aggressively
   • Recommendation: Verify API credentials and test with public endpoint

<b>Next Steps:</b>
   1. Review and select strategy above
   2. Update config.json with new parameters
   3. Restart bot with: <code>./bot_control.sh restart</code>
   4. Monitor logs: <code>./bot_control.sh logs</code>
"""
    return strategies


def check_and_alert():
    """Main monitoring loop - check bot state and send alerts"""
    monitor_state = load_monitor_state()
    
    # Verify bot is running
    if not is_bot_running():
        logger.error("❌ Bot process not running!")
        send_telegram_notification("❌ <b>ALERT: POLYREC Bot Crashed!</b>\n\nBot process is not running. Check logs immediately.")
        return
    
    # Parse current log state
    log_state = parse_log_state()
    logger.info(f"📊 Current state: {log_state['status']} | No-markets duration: {log_state['no_markets_duration_minutes']}m | Markets: {log_state['markets_found']}")
    
    # Alert 1: Markets detected
    if log_state['status'] == 'markets_found' and log_state['markets_found'] > 0:
        last_notified = monitor_state.get('last_market_notification')
        if not last_notified or (datetime.utcnow() - datetime.fromisoformat(last_notified)).total_seconds() > 600:
            # Only notify every 10 minutes max
            message = f"✅ <b>MARKETS DETECTED!</b>\n\n🎯 {log_state['markets_found']} tradeable markets found\n⏰ Time: {log_state['last_check_time']}\n\n🚀 Bot is now executing trades..."
            send_telegram_notification(message)
            monitor_state['last_market_notification'] = datetime.utcnow().isoformat()
            save_monitor_state(monitor_state)
    
    # Alert 2: Trade executed
    if log_state['last_trade_time']:
        message = f"💰 <b>TRADE EXECUTED!</b>\n\n⏰ Time: {log_state['last_trade_time']}\n📊 Check logs for details: <code>./bot_control.sh logs</code>"
        send_telegram_notification(message)
    
    # Alert 3: Extended no-markets condition
    if log_state['no_markets_duration_minutes'] >= NO_MARKETS_TIMEOUT_MINUTES and not monitor_state.get('pause_initiated'):
        logger.warning(f"⚠️ No markets for {log_state['no_markets_duration_minutes']} minutes. Initiating pause...")
        
        message = f"⏸️ <b>BOT PAUSED - NO MARKETS</b>\n\nNo tradeable markets found for <b>{log_state['no_markets_duration_minutes']} minutes</b>.\n\n🤖 Bot has been paused.\n\n📋 Review improvement strategies below and restart when ready."
        send_telegram_notification(message)
        
        # Pause the bot
        pause_bot()
        monitor_state['pause_initiated'] = True
        save_monitor_state(monitor_state)
        
        # Send improvement strategies
        if not monitor_state.get('improvement_strategies_sent'):
            time.sleep(2)
            strategies = generate_improvement_strategies()
            send_telegram_notification(strategies)
            monitor_state['improvement_strategies_sent'] = True
            save_monitor_state(monitor_state)
    
    # Alert 4: Extended pause warning (before pause)
    if NO_MARKETS_TIMEOUT_MINUTES - 10 <= log_state['no_markets_duration_minutes'] < NO_MARKETS_TIMEOUT_MINUTES:
        last_warning = monitor_state.get('last_pause_warning')
        if not last_warning or (datetime.utcnow() - datetime.fromisoformat(last_warning)).total_seconds() > 300:
            message = f"⚠️ <b>PAUSE WARNING</b>\n\nNo markets for {log_state['no_markets_duration_minutes']} minutes.\n\nBot will pause in ~{NO_MARKETS_TIMEOUT_MINUTES - log_state['no_markets_duration_minutes']} minutes if no markets appear."
            send_telegram_notification(message)
            monitor_state['last_pause_warning'] = datetime.utcnow().isoformat()
            save_monitor_state(monitor_state)


def main():
    """Main monitoring daemon"""
    logger.info("🚀 POLYREC Monitor started")
    logger.info(f"   Watchdog timeout: {NO_MARKETS_TIMEOUT_MINUTES} minutes")
    logger.info(f"   Check interval: {MARKET_DETECTION_TIMEOUT} seconds")
    
    # Verify Telegram is configured
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        logger.warning("⚠️ Telegram not configured. Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID")
        logger.warning("   Skipping notifications but continuing monitoring...")
    
    try:
        while True:
            try:
                check_and_alert()
            except Exception as e:
                logger.error(f"❌ Error in monitoring loop: {e}")
                import traceback
                traceback.print_exc()
            
            time.sleep(MARKET_DETECTION_TIMEOUT)
    
    except KeyboardInterrupt:
        logger.info("🛑 Monitor stopped by user")
        sys.exit(0)


if __name__ == '__main__':
    main()
