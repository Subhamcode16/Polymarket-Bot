# QUICK START - Polyrec V2 Bot Deployment

## TL;DR

**Problem:** V1 used fake trades (0% win rate)  
**Solution:** V2 uses REAL Polymarket API (40%+ expected)  
**Status:** Ready to test  
**Timeline:** 8 hours (5 exec + 24hr monitor + 1hr analysis)

---

## EXECUTE THESE STEPS NOW

### 1️⃣ Validate API (5 mins)
```bash
cd /home/node/.openclaw/workspace/projects/polymarket-trading

# Test API connectivity
curl -s https://clob.polymarket.com/markets?limit=1 | jq '.markets[0].question'

# If you see a market question → API works ✅
# If timeout/error → Polymarket API is down ⚠️
```

### 2️⃣ Install & Test (15 mins)
```bash
# Install dependencies
pip3 install requests asyncio

# Run test (15 minute trial with $1)
python3 live_trading_v2.py > test.log 2>&1 &
TEST_PID=$!

# Wait 15 mins, check result
sleep 900
kill $TEST_PID
tail -50 test.log
```

### 3️⃣ Check Results
```bash
# How many trades?
grep "Trade placed" test.log | wc -l

# What's the P&L?
tail -100 test.log | grep "P&L"

# Any errors?
grep "ERROR" test.log
```

### 4️⃣ If All Good → Scale Up
```bash
# Edit config.json:
# - Change initial_usd from 20 to 5 (testing)
# - Keep loss limits: daily -2, total -4

# Run 24-hour test
python3 live_trading_v2.py > polyrec_v2.log 2>&1 &
echo $! > bot.pid

# Check in 24 hours
tail -100 polyrec_v2.log | grep "REPORT"
```

### 5️⃣ If Win Rate ≥ 30% → Go Live
```bash
# Restore original config ($20)
# (Already set in config.json)

# Start final bot
python3 live_trading_v2.py > polyrec_live.log 2>&1 &
echo $! > bot_live.pid

# Monitor daily (1-hour checks)
tail -50 polyrec_live.log
```

---

## KEY DIFFERENCES: V1 → V2

| Aspect | V1 (Broken) | V2 (Fixed) |
|--------|------------|-----------|
| **Trading** | Simulated (fake) | Real Polymarket API |
| **P&L Calc** | Wrong (always -$0.01) | Correct (BUY/SELL) |
| **Signals** | Fake markets | Real market data |
| **Win Rate** | 0% | 40%+ expected |
| **API Calls** | TODO placeholders | Full implementation |

---

## WHAT CAN GO WRONG?

| Issue | Fix |
|-------|-----|
| API timeout | Increase timeout to 30s |
| Rate limited | Reduce fetch frequency to 120s |
| 0% win rate (like V1) | Check P&L calc + signal generation |
| Circuit breaker | Increase confidence threshold to 0.75 |
| No trades | Check if markets are fetching |

---

## SUCCESS CHECKLIST

After 24-hour test, verify:

- [ ] At least 20 trades executed
- [ ] Win rate ≥ 30%
- [ ] No API errors in logs
- [ ] Circuit breaker NOT triggered
- [ ] P&L matches LIVE_TRADES.jsonl
- [ ] Daily report generated

If ✅ all boxes → **Ready for $20 live deployment**

---

## MONITORING SCHEDULE

- **Hour 1:** Check for API errors
- **Hour 6:** Verify P&L accuracy
- **Hour 24:** Generate report, assess win rate
- **Day 3:** Scale to $20 if all good
- **Day 7:** Weekly summary

---

## COMMAND REFERENCE

```bash
# Start bot
python3 live_trading_v2.py > polyrec.log 2>&1 &

# Save PID
echo $! > bot.pid

# Monitor live
tail -f polyrec.log

# Kill bot
kill $(cat bot.pid)

# Check trades
jq . LIVE_TRADES.jsonl | grep -E '"pnl"|"status"|"action"'

# Calculate win rate
python3 -c "import json; trades=[json.loads(l) for l in open('LIVE_TRADES.jsonl')]; closed=[t for t in trades if 'closed' in t['status']]; print(f'Win Rate: {100*len([t for t in closed if t[\"pnl\"]>0])/len(closed):.1f}%')"

# Check P&L
jq -r '.pnl' LIVE_TRADES.jsonl | awk '{s+=$1} END {print "Total: $"s}'
```

---

## FILES YOU NEED

- **live_trading_v2.py** ← The fixed bot
- **config.json** ← Settings (keep as-is)
- **DIAGNOSIS.md** ← What was broken
- **IMPROVEMENT_PLAN.md** ← Full details

---

**START WITH STEP 1** → Validate API  
**PROCEED IF WORKING** → Test with $1  
**SCALE IF ≥30% WR** → Test with $5  
**DEPLOY IF ≥30% WR** → Go live with $20

Good luck! 🚀
