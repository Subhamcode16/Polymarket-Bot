# POLYREC Monitor & Watchdog System

## Overview

The POLYREC Monitor is a production-grade alerting and watchdog system that:

✅ **Notifies you immediately** when markets are detected  
✅ **Alerts on every trade execution** with details  
✅ **Pauses bot automatically** if no markets found for 30+ minutes  
✅ **Recommends improvement strategies** when bot stalls  

---

## Quick Start

### 1. Setup Telegram Notifications (Optional but Recommended)

```bash
cd /home/node/.openclaw/workspace/projects/polymarket-trading
./setup_telegram.sh
```

Follow the interactive setup:
- Get a Telegram Bot Token from @BotFather
- Get your Chat ID from the getUpdates API
- Script automatically adds to `.env`

### 2. Start the Bot + Monitor

```bash
# Start trading bot
./bot_control.sh start

# Start monitoring daemon (in separate terminal or background)
./bot_control.sh monitor-start
```

### 3. Monitor the Status

```bash
# Check bot status
./bot_control.sh status

# Check monitor status
./bot_control.sh monitor-status

# Watch logs live
./bot_control.sh logs
```

---

## Monitor Capabilities

### Alert 1: Market Detection 🎯

**When:** Markets that pass trading filters are found  
**Notification:** 
```
✅ MARKETS DETECTED!

🎯 5 tradeable markets found
⏰ Time: 2026-04-05 19:05:30

🚀 Bot is now executing trades...
```

**Frequency:** Once per 10 minutes (if markets persist)

---

### Alert 2: Trade Execution 💰

**When:** Bot successfully places an order  
**Notification:**
```
💰 TRADE EXECUTED!

⏰ Time: 2026-04-05 19:07:15
📊 Check logs for details
```

**Frequency:** Every trade execution

---

### Alert 3: Extended No-Markets Warning ⚠️

**When:** No tradeable markets for 20+ minutes  
**Notification:**
```
⚠️ PAUSE WARNING

No markets for 20 minutes.

Bot will pause in ~10 minutes if no markets appear.
```

**Frequency:** Once when threshold reached

---

### Alert 4: Bot Pause & Improvement Strategies 🔧

**When:** No markets found for 30+ minutes  
**Actions:**
1. Bot is **automatically paused**
2. Telegram notification sent with strategies
3. Monitor stops polling (you can restart manually)

**Notification Includes:**

```
⏸️ BOT PAUSED - NO MARKETS

No tradeable markets found for 30 minutes.

🤖 Bot has been paused.

📋 Review improvement strategies below and restart when ready.

---

🔧 RECOMMENDED IMPROVEMENT STRATEGIES

1️⃣ Market Filter Analysis
   • Check if volume/liquidity thresholds are too strict
   • Recommendation: Relax volume minimums to 20-50% of current

2️⃣ Market Types Expansion
   • Currently filtering: Event markets only
   • Expand to: Sports, politics, crypto price markets
   • New markets appear every 2-4 hours in these categories

3️⃣ Time-Based Scheduling
   • Polymarket peak liquidity: 2-10 PM UTC (US trading hours)
   • Recommendation: Reduce sampling frequency during off-hours

4️⃣ Confidence Score Calibration
   • Bot requires 7+ confidence minimum
   • Many markets available at 5-6 confidence
   • Recommendation: Reduce minimum to 6.0 with tighter stop-loss

5️⃣ API Health Check
   • Verify API credentials and test with public endpoint

Next Steps:
   1. Review and select strategy above
   2. Update config.json with new parameters
   3. Restart bot with: ./bot_control.sh restart
   4. Monitor logs: ./bot_control.sh logs
```

---

## Configuration

### Watchdog Timeouts

Edit `polyrec_monitor.py` to adjust:

```python
NO_MARKETS_TIMEOUT_MINUTES = 30    # Pause if no markets for 30+ minutes
MARKET_DETECTION_TIMEOUT = 60      # Check every 60 seconds
```

### Telegram Setup (Manual)

If the script doesn't work, manually add to `.env`:

```bash
TELEGRAM_BOT_TOKEN=123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11
TELEGRAM_CHAT_ID=987654321
```

---

## Troubleshooting

### Monitor Not Sending Notifications

1. Verify Telegram credentials:
   ```bash
   grep TELEGRAM ~/.openclaw/workspace/projects/polymarket-trading/.env
   ```

2. Check monitor logs:
   ```bash
   ./bot_control.sh monitor-status
   tail -f polyrec_monitor.log
   ```

3. Test Telegram API manually:
   ```bash
   curl https://api.telegram.org/bot<YOUR_TOKEN>/getMe
   ```

### Monitor Running But Bot Paused?

If bot paused due to no-markets timeout:

1. Review the improvement strategies sent via Telegram
2. Update `config.json` with recommended changes
3. Restart:
   ```bash
   ./bot_control.sh restart
   ./bot_control.sh monitor-start
   ```

### Monitor Process Crashed?

Restart it:
```bash
./bot_control.sh monitor-stop
./bot_control.sh monitor-start
./bot_control.sh monitor-status
```

---

## Full Bot Management

```bash
# Bot Control
./bot_control.sh start              # Start trading bot
./bot_control.sh stop               # Stop trading bot
./bot_control.sh restart            # Restart trading bot
./bot_control.sh status             # Check bot status
./bot_control.sh logs               # Watch logs (live)

# Monitor Control
./bot_control.sh monitor-start      # Start monitoring daemon
./bot_control.sh monitor-stop       # Stop monitoring daemon
./bot_control.sh monitor-status     # Check monitor status
```

---

## State Files

Monitor creates state files to track:

- `.monitor_state.json` - Persistent state (last notifications, pause status)
- `polyrec_monitor.log` - Monitor activity log
- `polyrec_real_live.log` - Trading bot activity log (parsed by monitor)

---

## Production Deployment

For production use, consider:

1. **Systemd Service**: Use provided `polyrec.service`
   ```bash
   sudo cp polyrec.service /etc/systemd/system/
   sudo systemctl enable polyrec
   sudo systemctl start polyrec
   ```

2. **Monitor as Systemd Service**:
   Create `/etc/systemd/system/polyrec-monitor.service`:
   ```ini
   [Unit]
   Description=POLYREC Monitor
   After=network.target
   
   [Service]
   Type=simple
   User=node
   WorkingDirectory=/home/node/.openclaw/workspace/projects/polymarket-trading
   EnvironmentFile=/home/node/.openclaw/workspace/projects/polymarket-trading/.env
   ExecStart=/usr/bin/python3 polyrec_monitor.py
   Restart=always
   RestartSec=10
   StandardOutput=append:polyrec_monitor.log
   StandardError=append:polyrec_monitor.log
   
   [Install]
   WantedBy=multi-user.target
   ```

3. **Auto-Restart on Reboot**:
   ```bash
   sudo systemctl enable polyrec-monitor
   ```

---

## How It Works (Technical)

1. **Log Parser**: Monitor reads `polyrec_real_live.log` every 60 seconds
2. **State Detection**: Parses log entries to detect:
   - Market discovery (`Found N active, tradeable markets`)
   - Trade execution (`Order placed: <order_id>`)
   - No-markets duration (tracks timestamp of last market check)
3. **Alerting**: Sends Telegram notifications via API
4. **Watchdog**: If no markets for 30+ minutes:
   - Sends pause warning after 20 minutes
   - Pauses bot with `pkill -f python3 polyrec_real.py`
   - Sends improvement strategies
5. **State Persistence**: Stores in `.monitor_state.json` to avoid duplicate notifications

---

## Next Steps

1. Run `./setup_telegram.sh` to enable notifications
2. Start bot: `./bot_control.sh start`
3. Start monitor: `./bot_control.sh monitor-start`
4. Watch for alerts: Check Telegram or `./bot_control.sh monitor-status`
5. Review logs: `./bot_control.sh logs`

---

**Questions?** Check logs or reach out.
