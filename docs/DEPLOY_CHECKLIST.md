# POLYREC V2 DEPLOYMENT CHECKLIST

## Pre-Deployment (Before Running Any Tests)

- [ ] Reviewed DIAGNOSIS.md (understand what was broken)
- [ ] Reviewed QUICK_START.md (understand deployment steps)
- [ ] Backed up original config.json (just in case)
- [ ] Confirmed live_trading_v2.py exists (27.5 KB)
- [ ] Confirmed dependencies installed (requests, asyncio)

## Phase 1: Validation (5-15 minutes)

- [ ] Test API connectivity: `curl -s https://clob.polymarket.com/markets?limit=1`
- [ ] Confirm markets returned (not 404 or timeout)
- [ ] Install dependencies: `pip3 install requests`
- [ ] Run 15-minute dry-run: `python3 live_trading_v2.py > test.log 2>&1`
- [ ] Check for API errors: `grep ERROR test.log`
- [ ] Kill process: `kill $!`

**Gate:** If API connects and no errors → proceed to Phase 2

## Phase 2: 24-Hour Testing ($5 Capital)

- [ ] Edit config.json: change `initial_usd` from 20 to 5
- [ ] Clear old trades: `> LIVE_TRADES.jsonl && > DAILY_REPORTS.md`
- [ ] Start bot: `python3 live_trading_v2.py > polyrec_test.log 2>&1 &`
- [ ] Save PID: `echo $! > bot_test.pid`
- [ ] Wait 24 hours (monitor at 1h, 6h, 24h marks)

**Monitoring Schedule:**
- [ ] **Hour 1:** Check for API errors
  ```bash
  tail -50 polyrec_test.log | grep -E "ERROR|CIRCUIT|FAILED"
  ```
- [ ] **Hour 6:** Check P&L accuracy
  ```bash
  tail -100 polyrec_test.log | grep -E "Trade (placed|closed)|P&L"
  ```
- [ ] **Hour 24:** Generate metrics
  ```bash
  grep "closed" LIVE_TRADES.jsonl | wc -l
  jq -r '.pnl' LIVE_TRADES.jsonl | awk '{sum+=$1} END {print "P&L: $"sum}'
  ```

**Gate Criteria (All required to pass):**
- [ ] At least 20 trades executed
- [ ] Win rate ≥ 30% (calc: wins / closed_trades * 100)
- [ ] No "ERROR" in logs
- [ ] Circuit breaker NOT triggered (no "CIRCUIT_BREAKER" in logs)
- [ ] Total P&L ≥ -$0.50 (max loss for safety)

**If NOT all passing:**
- [ ] Review DIAGNOSIS.md for root cause
- [ ] Check IMPROVEMENT_PLAN.md troubleshooting section
- [ ] Fix issue and retry Phase 2

**If ALL passing:** → proceed to Phase 3

## Phase 3: Live Deployment ($20 Capital)

### Pre-Launch
- [ ] Restore config.json to original (initial_usd = 20)
- [ ] Back up test trades: `cp LIVE_TRADES.jsonl LIVE_TRADES_5USD_BACKUP.jsonl`
- [ ] Clear logs: `> LIVE_TRADES.jsonl && > DAILY_REPORTS.md`

### Launch
- [ ] Start bot: `python3 live_trading_v2.py > polyrec_live.log 2>&1 &`
- [ ] Save PID: `echo $! > bot_live.pid`
- [ ] Verify it's running: `ps aux | grep live_trading_v2`
- [ ] Document start time: `date > deployment_start.txt`

### Daily Monitoring (Repeat for 7 days)

**Daily Schedule:**
- [ ] **09:00 UTC:** Morning check (before markets open)
- [ ] **15:00 UTC:** Midday report (peak activity)
- [ ] **21:00 UTC:** Evening check (before close)
- [ ] **Next 06:00 UTC:** Overnight summary

**Hourly Check Script:**
```bash
echo "=== Polyrec Status ($(date)) ==="
tail -5 polyrec_live.log | grep -E "Trade|P&L|CIRCUIT|ERROR"
jq '.pnl' LIVE_TRADES.jsonl | tail -5
echo "Total P&L: $(jq -r '.pnl' LIVE_TRADES.jsonl | awk '{s+=$1} END {print s}')"
```

**Daily Metrics (Track in spreadsheet or notes):**

| Date | Trades | Win % | Daily P&L | Total P&L | Drawdown | Status |
|------|--------|-------|-----------|-----------|----------|--------|
| Mar 31 | ___ | __% | $____ | $____ | $____ | ✅/⚠️/❌ |
| Apr 01 | ___ | __% | $____ | $____ | $____ | ✅/⚠️/❌ |
| ... | ... | ... | ... | ... | ... | ... |

**Critical Alerts (Watch for these):**
- [ ] Daily P&L < -$2.00 → Circuit breaker will trigger
- [ ] Total P&L < -$4.00 → System will stop
- [ ] "ERROR" in logs → Investigate immediately
- [ ] Win rate < 20% → Review signal generation
- [ ] No trades for 1 hour → Check if markets are fetching

## Phase 3: Success Criteria (Day 7)

**Final Assessment (All required):**
- [ ] Total trades executed: ≥ 50
- [ ] Overall win rate: ≥ 40%
- [ ] Positive P&L days: ≥ 5 out of 7
- [ ] Max daily loss: ≤ $1.50
- [ ] Total P&L: ≥ $0.00 (break-even minimum)
- [ ] Circuit breaker: NOT triggered
- [ ] API errors: 0 in 7 days
- [ ] P&L validated: 5+ trades manually verified

## Kill Bot (After Testing)

```bash
kill $(cat bot_live.pid)
# Or if unsure:
pkill -f live_trading_v2.py
# Verify:
ps aux | grep live_trading_v2
```

## Final Analysis

- [ ] Generate final report: `tail -100 DAILY_REPORTS.md`
- [ ] Calculate metrics:
  ```bash
  python3 -c "
  import json
  trades = [json.loads(l) for l in open('LIVE_TRADES.jsonl')]
  closed = [t for t in trades if 'closed' in t['status']]
  print(f'Total: {len(closed)}')
  print(f'Wins: {len([t for t in closed if t[\"pnl\"]>0])} ({100*len([t for t in closed if t[\"pnl\"]>0])/len(closed):.1f}%)')
  print(f'P&L: ${sum(t[\"pnl\"] for t in closed):.2f}')
  "
  ```
- [ ] Archive logs: `tar czf polyrec_v2_results_$(date +%Y%m%d).tar.gz *.log *.jsonl DAILY_REPORTS.md`
- [ ] Document findings in MEMORY.md

## Success vs. Failure Path

### Success Path (Pass all Phase 3 criteria)
- [ ] System is stable and profitable
- [ ] Ready for longer-term operation
- [ ] Increase capital/positions next quarter
- [ ] Optimize signal generation further

### Partial Success Path (Meet some but not all criteria)
- [ ] Identify which criteria failed
- [ ] Review DIAGNOSIS.md for fixes
- [ ] Adjust config and retry
- [ ] Do NOT scale capital until fully passing

### Failure Path (Can't meet Phase 3 criteria)
- [ ] Kill bot immediately: `kill $(cat bot_live.pid)`
- [ ] Back up all logs and trades
- [ ] Review detailed logs: `tail -200 polyrec_live.log`
- [ ] Check IMPROVEMENT_PLAN.md troubleshooting
- [ ] Submit issue report with logs
- [ ] Revert to V1 if needed (rollback plan in IMPROVEMENT_PLAN.md)

## Rollback Plan (If major issues)

```bash
# Stop V2
kill $(cat bot_live.pid)

# Restore original
rm live_trading_v2.py
cp live_trading_original_backup.py live_trading.py

# Clear logs
> LIVE_TRADES.jsonl
> DAILY_REPORTS.md

# Restart V1 (if needed)
python3 live_trading.py
```

## Questions to Answer During Testing

1. **Are P&L calculations accurate?**
   - [ ] Yes, manually verified 5+ trades
   - [ ] No, discrepancies found (document them)

2. **Is the bot stable?**
   - [ ] Yes, no crashes or errors
   - [ ] No, frequent API errors or timeouts

3. **Is the signal quality good?**
   - [ ] Yes, win rate ≥ 40%
   - [ ] No, win rate < 40% (need better signals)

4. **Does risk management work?**
   - [ ] Yes, circuit breaker tested and working
   - [ ] No, circuit breaker didn't trigger when it should

5. **Is it sustainable?**
   - [ ] Yes, can run 24/7 without issues
   - [ ] No, needs optimization (which part?)

## Final Approval Criteria

**All of these must be TRUE:**
- [ ] Phase 1 passed (API working)
- [ ] Phase 2 passed (24-hour test with $5)
- [ ] Phase 3 passed (7-day test with $20)
- [ ] All metrics meet success criteria
- [ ] No critical issues found
- [ ] P&L is verified manually

**If ALL TRUE:** ✅ System is approved for continuation  
**If ANY FALSE:** ⚠️ Pause and investigate before continuing

---

## Document Locations

- **Core Bot:** `live_trading_v2.py`
- **Root Cause:** `DIAGNOSIS.md`
- **Deployment Guide:** `IMPROVEMENT_PLAN.md`
- **Quick Reference:** `QUICK_START.md`
- **Execution Summary:** `EXECUTION_SUMMARY.md`
- **All Improvements:** `ALL_IMPROVEMENTS.md`
- **Config:** `config.json`
- **Logs:** `polyrec_test.log` / `polyrec_live.log`
- **Trades:** `LIVE_TRADES.jsonl`
- **Reports:** `DAILY_REPORTS.md`

---

**Checklist Status:** Ready to execute  
**Next Step:** Start Phase 1 (API validation)  
**Time Estimate:** 8 hours total (5 exec + 24hr test + 1 analysis)
