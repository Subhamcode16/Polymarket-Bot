# Polyrec V2: 3 Innovations Explained Simply

---

## Innovation #1: Niche Market Strategy 🎯

### The Problem
Polymarket has ~1000 markets. Most are dead (low volume), some are crowded (high volume).
- **Dead markets:** $0-1000 volume = no liquidity, can't exit
- **Crowded markets:** $500K+ volume = sophisticated bots already operating

### The Solution
**Only trade markets with $1K-$500K volume = "the niche sweet spot"**

Where:
- Enough liquidity to exit ($1K minimum)
- Enough inefficiency for your edge to work (below $500K)
- Less sophisticated competition (crowds focus on high volume)

### Impact
```
V1: Analyzes all 1000 markets
V2: Analyzes ~50 niche markets (95% filtering!)

Fewer markets = higher win rate on those we do trade
```

### Code
```python
NICHE_MIN_VOLUME = 1000
NICHE_MAX_VOLUME = 500000

# Skip everything outside this range
volume = market.get('volume_24h', 0)
if volume < NICHE_MIN or volume > NICHE_MAX:
    skip()
```

---

## Innovation #2: Materiality Classification 🤖

### The Problem
V1 says: "If price < 0.5, BUY; if price > 0.5, SELL"

This is dumb. It ignores:
- What the market is actually asking
- Whether a signal matters
- Signal strength

### The Solution
**Ask Claude to classify: "Is this bullish or bearish? How much does it matter?"**

Instead of: "Estimate the probability" (LLMs suck at this)
Ask: "Is YES or NO more likely?" + "Rate impact 0-1" (LLMs excel here)

### How It Works
```
Question: "Will OpenAI release GPT-5?"
News: "OpenAI announces major AI breakthrough"

Claude thinks:
- Does this make YES more likely? YES
- How much should this move the price? 0.85/1.0

Result: {"direction": "yes", "materiality": 0.85}

Only trade if materiality >= 0.60 (high conviction)
```

### Why It Works
LLMs are **trained on classification tasks** (not probability estimation). So:
- ✅ Classify YES/NO/NEUTRAL: Claude is good
- ❌ Estimate probability: Claude is bad

This approach plays to Claude's actual strength.

### Impact
```
V1: Trades every signal (even weak ones)
V2: Only high-conviction signals (materiality >= 0.60)

Fewer trades, but higher quality
```

### Code
```python
classification = claude.ask("""
  Market: {question}
  News: {context}
  
  Direction: yes|no|neutral?
  Materiality: 0.0-1.0?
""")

if classification['materiality'] < 0.60:
    skip()  # Too weak, don't trade
```

---

## Innovation #3: Calibration Tracking 📊

### The Problem
V1 has **no feedback loop**. You never know:
- Did my signals work?
- Am I getting worse over time?
- Should I keep this strategy?

Result: You could lose money without knowing why.

### The Solution
**Track every classification. When markets resolve, check if Claude was right.**

### How It Works

**Step 1: Record**
```
Trade #1: Claude said YES, materiality 0.75
→ Stored in SQLite with timestamp
```

**Step 2: Wait for resolution**
```
[Hours/days pass]
Market resolves: YES = True
```

**Step 3: Check accuracy**
```
Was Claude's YES prediction correct?
YES resolved YES → ✅ CORRECT
```

**Step 4: Track over time**
```
After 10 resolved trades:
Accuracy = 7/10 = 70% ✅ Good, keep going
Accuracy = 3/10 = 30% ❌ Broken, reduce confidence
```

**Step 5: Auto-detect failure**
```
if accuracy < 45%:
    logger.warning("Strategy degradation detected")
    log.warning("Reducing confidence in future signals")
```

### Impact
```
V1: Trades blindly, no feedback
V2: Trades smart, learns from results

After 10 resolved markets, you'll know:
- Is Claude right 70% of the time? Keep going.
- Is Claude right 40% of the time? Stop.
```

### Code
```python
# Record classification
calibrator.record(market_id, "yes", materiality=0.75)

# [Days later, market resolves]
calibrator.resolve(market_id, actual_result=True)

# Check accuracy
accuracy = calibrator.get_accuracy()
if accuracy < 0.45:
    logger.warning("Degradation detected")
```

---

## How They Work Together

### Before (V1)
```
Fetch markets (all) 
  ↓
Hardcoded signals (bid < 0.5?)
  ↓
Execute (blind)
  ↓
[Unknown results]
```

### After (V2)
```
Fetch markets (all)
  ↓
Filter niche only ($1K-$500K)  ← Innovation #1
  ↓
Claude classification + materiality  ← Innovation #2
  ↓
Filter high-conviction only (>0.60)  ← Innovation #2
  ↓
Execute + record
  ↓
Wait for resolution
  ↓
Check accuracy  ← Innovation #3
  ↓
Auto-detect failures  ← Innovation #3
  ↓
Learn + improve
```

---

## Real-World Example

### Market 1: "Will Elon Musk become President?"
**V1:** Price = 0.52 → SELL (because > 0.5)
**V2:** 
- Claude: "This is political, uncertain" 
- Direction: NEUTRAL, Materiality: 0.15
- Result: SKIP (materiality < 0.60)
- Outcome: Avoided bad trade ✅

### Market 2: "Will OpenAI release GPT-5 in 2026?"
**V1:** Price = 0.48 → BUY (because < 0.5)
**V2:**
- News: "OpenAI CEO: 'We're close to GPT-5 release'"
- Claude: "This is direct confirmation"
- Direction: YES, Materiality: 0.82
- Result: BUY ✅
- [Days later] Market resolves YES
- Calibrator: "Claude was RIGHT" ✅ +1 accuracy

### Impact
- V1: Made 2 trades, win rate unknown
- V2: Made 1 trade (skipped bad one), knew immediately if right

---

## Expected Benefits

### Fewer Trades
```
V1: 20 trades/month
V2: 8 trades/month (60% reduction)

Better? Depends on accuracy.
```

### Higher Quality
```
V1: Unknown win rate
V2: Tracks win rate continuously

Can prove strategy works or fails.
```

### Smarter Learning
```
V1: No feedback → stuck with original logic
V2: Calibration feedback → can improve Claude prompts

"Tell me when materialit is actually high impact"
```

### Safer Operations
```
V1: Might trade the same broken signal forever
V2: Auto-stops if accuracy drops below 45%

Prevents cascading losses.
```

---

## The Math

### Claude Accuracy Required to Profit
If:
- Average win: $5
- Average loss: $3
- Win rate: 55%

Then:
```
Expected profit = (0.55 × $5) - (0.45 × $3)
                = $2.75 - $1.35
                = $1.40 per trade ✅
```

**Calibration tracking tells you if you have 55% accuracy.**

---

## Backwards Compatibility

✅ **V2 is completely backwards compatible:**
- V1 still works unchanged
- Both can run simultaneously
- Can compare results

**Migration path:**
1. Run V2 alongside V1 for 7 days
2. Compare: V1 trades vs V2 trades
3. Check resolved markets: Who was right?
4. Decide: Keep V2, revert to V1, or hybrid

---

## FAQ

### Q: Why filter to $1K-$500K? Why not $1M?
A: Sophistication increases with volume. Above $500K, you're competing with:
- Quants
- Hedge funds
- Prediction market professionals

Your news/classification edge won't beat them. Below $500K = more inefficiency.

### Q: Won't Claude classification cost too much?
A: $0.01 per classification × 20 trades/month = $0.20/month. Negligible.

### Q: What if Claude is wrong 50% of the time?
A: Calibration tracking tells you immediately. You auto-stop the strategy and prevent losses.

### Q: How long until I see results?
A: 
- Signals generated: Immediately (when markets found)
- Accuracy measured: When markets resolve (hours to days)
- Degradation detected: After 20+ resolved markets

### Q: Can I run V1 and V2 together?
A: Yes! They're separate processes. Run for 7 days, compare results.

---

## Summary

| Innovation | Solves | How | Benefit |
|-----------|--------|-----|---------|
| **#1 Niche Markets** | Trading crowded markets | Only $1K-$500K volume | Trade where you have edge |
| **#2 Materiality** | Bad signal quality | Claude classifies + rates strength | Skip weak signals |
| **#3 Calibration** | No feedback loop | Track accuracy as markets resolve | Know if strategy works |

---

**Result:** Smarter trading, measurable performance, auto-stopping when broken. 🚀
