# POLYREC Alert System - Setup & Configuration

## What's New (Apr 5, 2026)

You now have a **production-grade monitoring system** that:

✅ **Alerts you on market detection** - Know immediately when trading becomes possible  
✅ **Notifies every trade execution** - Real-time confirmation of all orders  
✅ **Auto-pauses on extended stalls** - Prevents wasted resources on no-market periods  
✅ **Recommends improvements** - Actionable strategies when bot pauses  

---

## Quick Setup (5 minutes)

### Step 1: Get Telegram Credentials

Open Telegram and do this once:

1. **Create a Bot:**
   - Find @BotFather on Telegram
   - Send `/newbot`
   - Follow the prompts
   - **Copy the token** it gives you (looks like: `123456:ABC-DEF1234...`)

2. **Get Your Chat ID:**
   - Send a message to your new bot
   - Open this in browser: `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates`
   - Replace `<YOUR_TOKEN>` with your actual token from step 1
   - Look for `"chat": { "id": <NUMBER>}` and copy that number

### Step 2: Configure Bot

```bash
cd /home/node/.openclaw/workspace/projects/polymarket-trading
./setup_telegram.sh
```

When prompted:
- Paste the token from Step 1
- Paste the chat ID from Step 2

Done! Credentials are saved to `.env`

---

## Running the System

### Start Everything

```bash
cd /home/node/.openclaw/workspace/projects/polymarket-trading

# In Terminal 1: Start the trading bot
./bot_control.sh start

# In Terminal 2: Start the monitor (sends alerts)
./bot_control.sh monitor-start

# In Terminal 3: Watch logs (optional)
./bot_control.sh logs
```

### Check Status

```bash
# Check if bot is running
./bot_control.sh status

# Check if monitor is running
./bot_control.sh monitor-status

# View monitor activity
tail -f polyrec_monitor.log
```

---

## What You'll Receive (Telegram Alerts)

### Alert Type 1: Markets Found 🎯
Sent when trading conditions are met:
```
✅ MARKETS DETECTED!

🎯 5 tradeable markets found
⏰ Time: 2026-04-05 19:05:30

🚀 Bot is now executing trades...
```

### Alert Type 2: Trade Executed 💰
Sent for each order placed:
```
💰 TRADE EXECUTED!

⏰ Time: 2026-04-05 19:07:15
📊 Check logs for details
```

### Alert Type 3: Pause Warning ⚠️
Sent if no markets for 20+ minutes:
```
⚠️ PAUSE WARNING

No markets for 20 minutes.

Bot will pause in ~10 minutes if no markets appear.
```

### Alert Type 4: Bot Paused + Strategies 🔧
Sent if bot stalls for 30+ minutes:
```
⏸️ BOT PAUSED - NO MARKETS

No tradeable markets found for 30 minutes.

🤖 Bot has been paused.

📋 Review improvement strategies below...

[Recommended strategies for improvement]
```

---

## Commands Reference

### Trading Bot Control
```bash
./bot_control.sh start              # Start trading bot
./bot_control.sh stop               # Stop trading bot
./bot_control.sh restart            # Restart trading bot
./bot_control.sh status             # Check bot status
./bot_control.sh logs               # Watch trading logs live
```

### Monitor Control
```bash
./bot_control.sh monitor-start      # Start monitor daemon
./bot_control.sh monitor-stop       # Stop monitor daemon
./bot_control.sh monitor-status     # Check monitor status
```

### Setup
```bash
./setup_telegram.sh                 # Setup/reconfigure Telegram
```

---

## Monitoring Behavior

### Market Detection Polling
- **Interval:** Every 60 seconds
- **What's checked:** `polyrec_real_live.log` for "Found N markets" entries
- **Alert sent:** When markets > 0 (once per 10 minutes if markets persist)

### Trade Detection
- **Interval:** Every 60 seconds
- **What's checked:** `polyrec_real_live.log` for "Order placed" entries
- **Alert sent:** Immediately on detection

### No-Markets Watchdog
- **Check interval:** Every 60 seconds
- **Threshold 1:** 20 minutes no-markets → Warning alert sent
- **Threshold 2:** 30 minutes no-markets → Bot pauses automatically
- **Auto-pause action:** `pkill -f python3 polyrec_real.py`
- **Recovery:** Manual restart via `./bot_control.sh start`

### Improvement Strategies
When bot pauses after 30 minutes:
1. Alert sent to Telegram with pause notification
2. Within 2 seconds, second message with 5 improvement strategies
3. Strategies include:
   - Market filter analysis
   - Market types expansion
   - Time-based scheduling
   - Confidence score calibration
   - API health checks

---

## Troubleshooting

### No Telegram Notifications?

1. **Check credentials are set:**
   ```bash
   grep TELEGRAM .env
   ```
   Should show two lines with bot token and chat ID

2. **Verify monitor is running:**
   ```bash
   ./bot_control.sh monitor-status
   ```

3. **Check monitor logs:**
   ```bash
   tail -20 polyrec_monitor.log
   ```
   Look for "Telegram notification sent" or error messages

4. **Test Telegram API manually:**
   ```bash
   TOKEN=your_token_here
   CHAT=your_chat_id_here
   curl -X POST "https://api.telegram.org/bot$TOKEN/sendMessage" \
     -d "chat_id=$CHAT" \
     -d "text=Test message from POLYREC"
   ```

### Monitor Process Stopped?

Restart it:
```bash
./bot_control.sh monitor-stop
./bot_control.sh monitor-start
./bot_control.sh monitor-status
```

### Bot Got Paused by Watchdog?

Review the improvement strategies in Telegram, then:
1. Update `config.json` with new parameters
2. Restart: `./bot_control.sh restart`
3. Restart monitor: `./bot_control.sh monitor-start`

---

## File Structure

```
polymarket-trading/
├── polyrec_real.py              # Main trading bot
├── polyrec_monitor.py           # NEW: Monitor daemon
├── bot_control.sh               # Bot management script
├── setup_telegram.sh            # NEW: Telegram setup
├── .env                         # Credentials (includes new TELEGRAM_*)
├── .monitor_state.json          # NEW: Monitor state (persistent)
├── polyrec_real_live.log        # Trading logs
├── polyrec_monitor.log          # NEW: Monitor logs
├── MONITOR_README.md            # NEW: Full documentation
└── ALERT_SYSTEM_SETUP.md        # This file
```

---

## Next Steps

1. ✅ **Setup Telegram** (5 mins)
   ```bash
   ./setup_telegram.sh
   ```

2. ✅ **Start the bot**
   ```bash
   ./bot_control.sh start
   ```

3. ✅ **Start the monitor**
   ```bash
   ./bot_control.sh monitor-start
   ```

4. ✅ **Verify it works**
   ```bash
   ./bot_control.sh monitor-status
   ```

5. ✅ **Watch for alerts** on Telegram

---

## Advanced: Customizing Watchdog Timeouts

Edit `polyrec_monitor.py` and change:

```python
# Line ~36
NO_MARKETS_TIMEOUT_MINUTES = 30    # Change to pause after N minutes
MARKET_DETECTION_TIMEOUT = 60      # Change check interval (seconds)
```

Then restart monitor:
```bash
./bot_control.sh monitor-restart
```

---

**Ready?** Start with `./setup_telegram.sh`!
