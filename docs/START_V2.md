# Quick Start: Running Polyrec V2

## What You Get

✅ **Innovation #1:** Niche market filtering (only $1K-$500K volume)  
✅ **Innovation #2:** Claude-powered materiality classification  
✅ **Innovation #3:** Calibration tracking with accuracy monitoring  

---

## Prerequisites

1. **ANTHROPIC_API_KEY** — Required for Claude
   ```bash
   echo $ANTHROPIC_API_KEY  # Should show: sk-ant-...
   ```

2. **Polymarket credentials** (same as V1)
   ```bash
   POLY_PRIVATE_KEY
   POLY_SAFE_ADDRESS
   POLY_API_KEY
   POLY_API_SECRET
   POLY_API_PASSPHRASE
   ```

3. **Python 3.8+**
   ```bash
   python3 --version  # Should be 3.8+
   ```

---

## 1-Minute Setup

```bash
cd /home/node/.openclaw/workspace/projects/polymarket-trading

# Run with environment variables
env \
  POLY_PRIVATE_KEY=0xec5a34f1baa1957d76e3725f9acb2e31e483404d979540c1d34889ecbcfad15a \
  POLY_SAFE_ADDRESS=0xb6ACE961639ac2fe7F10eE2f6a97140b565E0d1f \
  POLY_API_KEY=019d480b-ca61-7ad6-bf48-477dd524809f \
  POLY_API_SECRET=AVRo4rdofPNFde6p6RN8SxCqDqGxfVG1494dc5VmTfA= \
  POLY_API_PASSPHRASE=b92a46dc8850474ace0923f0c4685d2bb503a36f00aa1ff7233d2f87bbc42fa9 \
  ANTHROPIC_API_KEY=sk-ant-... \
  python3 polyrec_v2_innovations.py
```

---

## What to Expect

### Output Example
```
2026-04-04 13:30:00 - [POLYREC_V2] - INFO - 🚀 POLYREC V2 - INNOVATION-ENABLED TRADING
2026-04-04 13:30:00 - [POLYREC_V2] - INFO -    Wallet: 0xb6ACE961639ac2fe7F10eE2f6a97140b565E0d1f
2026-04-04 13:30:00 - [POLYREC_V2] - INFO -    Capital: $20 USDC
2026-04-04 13:30:00 - [POLYREC_V2] - INFO -    📊 Innovation #1: Niche markets only ($1,000-$500,000)
2026-04-04 13:30:00 - [POLYREC_V2] - INFO -    🤖 Innovation #2: Materiality classification (threshold: 0.6)
2026-04-04 13:30:00 - [POLYREC_V2] - INFO -    📈 Innovation #3: Calibration tracking (accuracy monitoring)

2026-04-04 13:30:02 - [POLYREC_V2] - INFO - 📊 Cycle 1 | Balance: $20.00
2026-04-04 13:30:02 - [POLYREC_V2] - INFO - 📈 Fetching real Polymarket markets (niche only)...
2026-04-04 13:30:03 - [POLYREC_V2] - INFO -    📊 Filtered 1000 total markets:
2026-04-04 13:30:03 - [POLYREC_V2] - INFO -       941 closed, 57 archived, 2 not accepting
2026-04-04 13:30:03 - [POLYREC_V2] - INFO -       950 outside niche range (>$500,000 or <$1,000)
2026-04-04 13:30:03 - [POLYREC_V2] - INFO -    ✅ Found 0 NICHE tradeable markets
```

**Breakdown:**
- If 0 niche markets found: Bot waits 5 minutes and retries
- If niche markets found: Claude classifies each one
- Only high-materiality signals (≥0.60) trigger trades

---

## Running in Background

### Option A: Simple Background Run
```bash
nohup bash -c '
cd /home/node/.openclaw/workspace/projects/polymarket-trading
export POLY_PRIVATE_KEY=0x...
export ANTHROPIC_API_KEY=sk-ant-...
python3 polyrec_v2_innovations.py
' > /tmp/polyrec_v2.log 2>&1 &

echo "Started. Check logs with: tail -f /tmp/polyrec_v2.log"
```

### Option B: Using Screen (Recommended)
```bash
screen -S polyrec_v2

# Inside screen:
cd /home/node/.openclaw/workspace/projects/polymarket-trading
export POLY_PRIVATE_KEY=0x...
export ANTHROPIC_API_KEY=sk-ant-...
python3 polyrec_v2_innovations.py

# To detach: Ctrl+A then D
# To reattach: screen -r polyrec_v2
```

---

## Monitoring

### Check if Running
```bash
ps aux | grep polyrec_v2
```

### Watch Logs
```bash
tail -f /tmp/polyrec_v2.log
```

### Check Calibration DB
```bash
sqlite3 /home/node/.openclaw/workspace/projects/polymarket-trading/calibration.db

# Inside sqlite:
SELECT COUNT(*) FROM classifications;  # How many trades recorded?
SELECT * FROM classifications;          # See all records
```

---

## Stopping

```bash
# If running in screen
screen -X -S polyrec_v2 quit

# If running with nohup
pkill -f "polyrec_v2_innovations.py"

# Verify stopped
ps aux | grep polyrec_v2
```

---

## Troubleshooting

### Error: "Missing ANTHROPIC_API_KEY"
```bash
export ANTHROPIC_API_KEY=sk-ant-...
# Then restart
```

### Error: "Missing Polymarket credentials"
```bash
# Make sure all 5 env vars are set:
echo $POLY_PRIVATE_KEY
echo $POLY_SAFE_ADDRESS
echo $POLY_API_KEY
echo $POLY_API_SECRET
echo $POLY_API_PASSPHRASE
```

### Error: "JSON decode error"
Claude response was invalid. Usually temporary. Bot will retry next cycle.

### Calibration DB locked
```bash
# Another instance running? Check:
ps aux | grep polyrec_v2

# Or close old connection:
sqlite3 calibration.db ".quit"
```

---

## Compare with V1

**Run both simultaneously:**

```bash
# Terminal 1: V1
nohup bash -c '
export POLY_PRIVATE_KEY=...
python3 polyrec_real.py
' > /tmp/polyrec_v1.log 2>&1 &

# Terminal 2: V2
nohup bash -c '
export POLY_PRIVATE_KEY=...
export ANTHROPIC_API_KEY=...
python3 polyrec_v2_innovations.py
' > /tmp/polyrec_v2.log 2>&1 &

# Watch both
tail -f /tmp/polyrec_v1.log
tail -f /tmp/polyrec_v2.log

# After 24h, compare:
# - How many trades each generated?
# - Any differences in market selection?
# - Any API errors?
```

---

## What to Watch For

### Signs It's Working:
- ✅ Logs show "Fetching real Polymarket markets"
- ✅ Shows filtered market count
- ✅ If markets found: Shows Claude classifications
- ✅ Creates calibration.db
- ✅ Records classifications in DB

### Signs of Problems:
- ❌ Crashes within first minute (bad creds or missing deps)
- ❌ "API 403" errors (auth issues)
- ❌ "JSON decode error" (Claude response invalid)
- ❌ Database locked (multiple instances?)

---

## First 24 Hours Checklist

- [ ] Bot starts without crashing
- [ ] Logs show "Fetching markets" every 5 min
- [ ] If niche markets found: See Claude classifications
- [ ] calibration.db gets created
- [ ] No API errors in logs
- [ ] Can query calibration DB without errors

---

## Next Steps

1. **Run for 24-48 hours** to see normal operation
2. **Compare V1 vs V2** (if running both):
   - V1: X trades total
   - V2: Y trades total (should be fewer due to niche filter)
3. **Wait for market resolutions** (could take days):
   - Check calibration accuracy
   - See if Claude was right
4. **Decide**: Keep V2 or revert to V1

---

## Support

**If something breaks:**
1. Check logs: `tail -50 /tmp/polyrec_v2.log`
2. Verify env vars: `echo $ANTHROPIC_API_KEY`
3. Test Claude: 
   ```python
   from anthropic import Anthropic
   client = Anthropic()
   response = client.messages.create(model="claude-3-5-haiku-20241022", max_tokens=10, messages=[{"role": "user", "content": "hi"}])
   print(response.content[0].text)
   ```
4. Restart fresh

---

**Status:** Ready to run. Go ahead and start! 🚀
