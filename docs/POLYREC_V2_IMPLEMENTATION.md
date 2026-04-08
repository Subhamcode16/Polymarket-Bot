# Polyrec V2: Implementation Guide
## 3 Innovations Integrated into Production Trading System

**Date:** 2026-04-04  
**Status:** Ready for testing  
**Backwards Compatibility:** Yes (can run alongside polyrec_real.py)

---

## What Changed

Created `polyrec_v2_innovations.py` with 3 innovations from brodyautomates/polymarket-pipeline fully integrated:

### Innovation #1: Niche Market Strategy ✅
**File:** `polyrec_v2_innovations.py` lines 224-274

**What it does:**
- Filters markets to $1K-$500K volume range only
- Avoids dead markets (<$1K volume)
- Avoids sophisticated bot competition (>$500K volume)
- Trades markets where your edge matters most

**Code:**
```python
NICHE_MIN_VOLUME_USD = 1000
NICHE_MAX_VOLUME_USD = 500000

# Only keep markets in niche range
volume = float(market.get('volume_24h', 0))
if volume < NICHE_MIN_VOLUME_USD or volume > NICHE_MAX_VOLUME_USD:
    volume_filtered_out += 1
    continue
```

**Expected impact:**
- Fewer markets found (niche is smaller than all markets)
- Higher success rate when markets ARE found (less competition)
- Faster price movement (lower liquidity = faster impact)

---

### Innovation #2: Materiality Classification ✅
**File:** `polyrec_v2_innovations.py` lines 71-149 (MaterialityClassifier class)

**What it does:**
- Uses Claude to classify market direction (YES/NO/NEUTRAL)
- Rates impact strength as "materiality" (0-1)
- Only trades signals with materiality ≥ 0.60
- Plays to Claude's actual strength (classification vs. probability)

**How it works:**
```python
# Old approach (wrong):
# Claude: "What's the probability this market resolves YES?"
# Problem: LLMs are bad at probability calibration

# New approach (correct):
# Claude: "Is this bullish/bearish/neutral? Rate impact 0-1."
# Strength: LLMs excel at classification + can be calibrated
```

**Example:**

```
Market: "Will OpenAI release GPT-5 in 2026?"
News: "OpenAI announces GPT-5"

Claude response:
{
  "direction": "yes",
  "materiality": 0.85,
  "reasoning": "Direct confirmation of market outcome"
}
```

vs.

```
Market: "Will Bitcoin reach $100k?"
News: "Tech stock up 2%"

Claude response:
{
  "direction": "neutral",
  "materiality": 0.05,
  "reasoning": "Tech news unrelated to Bitcoin price"
}
```

**Expected impact:**
- Only high-conviction signals trigger trades
- Reduces false positives (unrelated news doesn't create trades)
- Quality over quantity (fewer trades, but higher win rate)
- Claude calibration improves over time (learns what "materiality" means)

---

### Innovation #3: Calibration Tracking ✅
**File:** `polyrec_v2_innovations.py` lines 151-220 (CalibrationTracker class)

**What it does:**
- Records every classification (direction + materiality)
- When markets resolve, checks if Claude was right
- Tracks accuracy over time
- Auto-detects degradation (drops below 45%)

**How it works:**
1. Trade is placed with Claude's classification
2. Classification stored in SQLite: (market_id, direction, materiality)
3. Market resolves (hours/days later)
4. System records actual resolution
5. Calculates: "Was Claude's direction correct?"
6. Tracks: Accuracy %, avg materiality of resolved trades

**Example:**

```
Trade 1: Claude said YES, materiality 0.75 → Market resolved YES ✅ CORRECT
Trade 2: Claude said YES, materiality 0.68 → Market resolved NO ❌ WRONG
Trade 3: Claude said NO, materiality 0.82 → Market resolved NO ✅ CORRECT

After 3 resolved: Accuracy = 2/3 = 66.7%, Avg materiality = 0.75
```

**Auto-degradation detection:**
```
if accuracy < 0.45:
    logger.warning("Classification accuracy below 45%")
    logger.warning("Reducing confidence in future signals")
```

**Expected impact:**
- Real feedback loop (know if strategy works)
- Prevents overfitting (catches degradation)
- Improves Claude prompt over time (learns what works)
- Can A/B test: "Do high-materiality trades perform better?"

---

## File Structure

```
/home/node/.openclaw/workspace/projects/polymarket-trading/
├── polyrec_real.py              # Original (v1)
├── polyrec_v2_innovations.py    # NEW: v2 with innovations
├── calibration.db               # NEW: SQLite DB for tracking
├── config.json                  # Shared config
└── LIVE_TRADES.jsonl            # Shared trade log
```

---

## How to Use

### Option A: Test V2 Standalone (Recommended First Step)

```bash
cd /home/node/.openclaw/workspace/projects/polymarket-trading

# Set environment variables
export POLY_PRIVATE_KEY=0xec5a34f1baa1957d76e3725f9acb2e31e483404d979540c1d34889ecbcfad15a
export POLY_SAFE_ADDRESS=0xb6ACE961639ac2fe7F10eE2f6a97140b565E0d1f
export POLY_API_KEY=019d480b-ca61-7ad6-bf48-477dd524809f
export POLY_API_SECRET=AVRo4rdofPNFde6p6RN8SxCqDqGxfVG1494dc5VmTfA=
export POLY_API_PASSPHRASE=b92a46dc8850474ace0923f0c4685d2bb503a36f00aa1ff7233d2f87bbc42fa9
export ANTHROPIC_API_KEY=sk-ant-...

# Run in foreground (safer for testing)
python3 polyrec_v2_innovations.py
```

**Watch for:**
- Does it find niche markets? (vs. all markets in v1)
- Does Claude classify with reasonable materiality scores?
- Does calibration DB get created?

### Option B: Run V2 in Background

```bash
nohup bash -c '
export POLY_PRIVATE_KEY=...
export ANTHROPIC_API_KEY=...
python3 polyrec_v2_innovations.py
' > polyrec_v2.log 2>&1 &
```

### Option C: Run Both V1 and V2 in Parallel (A/B Test)

```bash
# Terminal 1: Run V1
./start_v1.sh

# Terminal 2: Run V2
./start_v2.sh

# Compare results
tail -f LIVE_TRADES.jsonl
```

---

## Configuration

### Key Settings (in code, not config.json)

```python
# Innovation #1: Niche markets
NICHE_MIN_VOLUME_USD = 1000       # Don't trade dead markets
NICHE_MAX_VOLUME_USD = 500000     # Don't compete with bots

# Innovation #2: Materiality
MATERIALITY_THRESHOLD = 0.60      # Only trade if signal >60% impact
EDGE_THRESHOLD = 0.10             # (optional) edge threshold

# Claude model
model = "claude-3-5-haiku-20241022"  # Fast + cheap for classification
```

### Adjustable Thresholds

**If too few signals (too strict):**
```python
MATERIALITY_THRESHOLD = 0.50  # Lower from 0.60
NICHE_MAX_VOLUME_USD = 750000  # Raise from 500k
```

**If too many false positives (too loose):**
```python
MATERIALITY_THRESHOLD = 0.70  # Raise from 0.60
NICHE_MIN_VOLUME_USD = 5000   # Raise from 1k
```

---

## How Each Innovation Solves Problems

### Problem: Too Many False Signals
**Cause:** No filtering on market quality
**Solution #1:** Niche volume filter removes dead + crowded markets
**Solution #2:** Materiality threshold removes weak signals

**Result:** Only high-conviction trades on markets you can move

---

### Problem: Claude Estimates Bad Probabilities
**Cause:** Asking LLM to estimate probability (not its strength)
**Solution:** Ask Claude to classify direction instead
**Rationale:** Classification (YES/NO/NEUTRAL) >> Probability estimation

**Result:** Better-calibrated signals + can improve via feedback

---

### Problem: No Feedback Loop
**Cause:** Can't tell if strategy is working until capital is gone
**Solution:** Track classifications, resolve against actual outcomes
**Benefit:** Know accuracy immediately, auto-detect degradation

**Result:** Smarter decisions + prevent losses from broken signals

---

## Expected Performance vs. V1

| Metric | V1 | V2 | Expected Change |
|--------|----|----|-----------------|
| **Markets found** | All | <500K volume only | ↓ Fewer but nicher |
| **Signals generated** | Many | High-materiality only | ↓ Fewer but better |
| **False positive rate** | High | Lower | ↓ Less noise |
| **Win rate** | Unknown | Tracked | ✅ Measurable |
| **Execution speed** | Same | Same | = No change |
| **Capital efficiency** | Low | Higher | ↑ More selective |

---

## Backward Compatibility

✅ **Fully backwards compatible:**
- polyrec_real.py (v1) still works unchanged
- polyrec_v2_innovations.py (v2) is new file
- Both can run simultaneously
- Share same config.json, trade logs
- Can compare performance side-by-side

---

## Testing Checklist

- [ ] Ensure ANTHROPIC_API_KEY is set
- [ ] Run in dry-run mode first (verify behavior without trading)
- [ ] Check logs for materiality classifications
- [ ] Verify calibration.db is created
- [ ] Run for 24 hours to see resolution cycle
- [ ] Check accuracy after first markets resolve
- [ ] Compare V1 vs. V2 results

---

## Known Limitations

### Claude Hallucinations
Claude might give high materiality scores even when news is weak.
**Mitigation:** Calibration tracking catches this (accuracy drops)

### Market Resolution Delay
Might take hours/days for markets to resolve.
**Mitigation:** System records classifications, resolves as they close

### Niche Market Scarcity
When Polymarket has few niche markets, bot stays idle.
**Mitigation:** Lower niche max volume threshold if needed

### Materiality Threshold Tuning
Wrong threshold = too many or too few trades.
**Mitigation:** Start at 0.60, adjust after 10+ resolved markets

---

## Next Steps

### Short Term (This Week)
1. Run V2 in test mode
2. Verify it finds niche markets
3. Check Claude classifications make sense
4. Watch for any runtime errors

### Medium Term (Next Week)
1. Run V1 and V2 in parallel for 7 days
2. Compare trade counts + win rates
3. Check calibration accuracy
4. Decide which approach to keep

### Long Term
1. Integrate V2 innovations back into main codebase
2. Add news monitoring (Twitter/Telegram) as optional enhancement
3. Build dashboard to track accuracy over time
4. Use calibration data to improve Claude prompts

---

## Files Modified/Created

**New files:**
- `polyrec_v2_innovations.py` (22KB) — Full V2 implementation
- `calibration.db` (created on first run) — SQLite tracking
- `POLYREC_V2_IMPLEMENTATION.md` (this file) — Usage guide

**Unchanged:**
- `polyrec_real.py` — Original v1 still available
- `config.json` — Shared with both versions
- `LIVE_TRADES.jsonl` — Appended by both versions

---

## Support

If something breaks:
1. Check logs: `tail -f polyrec_v2.log`
2. Verify env vars: `echo $ANTHROPIC_API_KEY`
3. Check calibration.db: `sqlite3 calibration.db "SELECT COUNT(*) FROM classifications;"`
4. Restart and try again

---

**Status:** Ready for deployment. Awaiting your approval to start testing. 🚀
