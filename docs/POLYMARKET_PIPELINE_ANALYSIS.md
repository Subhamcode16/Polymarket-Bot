# Polymarket Pipeline (brodyautomates) Analysis
## Study of V2 Strategy & Potential Implementations for Polyrec

**Source:** https://github.com/brodyautomates/polymarket-pipeline  
**Analysis Date:** 2026-04-04  
**Status:** For review only — no changes implemented

---

## Executive Summary

The brodyautomates repo uses an **event-driven approach** that's fundamentally different from our current polyrec strategy. Instead of waiting for markets to open, it **actively hunts for news events, classifies them with Claude, then finds matching markets to trade.**

### Core Difference: Pull vs. Push
- **Our approach (Polyrec):** Wait for markets → generate signals
- **Their approach (Pipeline):** Monitor news → find markets → generate signals

---

## Architecture Overview

### The V2 Pipeline (Recommended)

```
Twitter/Telegram/RSS Feeds
    ↓ (Real-time, <5 sec)
News Event Extraction
    ↓
Match to Niche Markets (<$500K volume)
    ↓
Claude Classification (bullish/bearish/neutral)
    ↓
Edge Detection + Quarter-Kelly Sizing
    ↓
Async Trade Execution (CLOB API)
    ↓
Outcome Tracking → Calibration
```

**Key Components:**
1. **news_stream.py** — Twitter API v2, Telegram channels, RSS fallback
2. **market_watcher.py** — WebSocket to Polymarket, live pricing, niche filter
3. **classifier.py** — Claude classification of news impact
4. **matcher.py** — Routes news events to relevant markets
5. **edge.py** — Edge detection + Kelly sizing
6. **executor.py** — Async order execution (dry-run + live)
7. **calibrator.py** — Tracks classification accuracy over time
8. **pipeline.py** — Event-driven orchestrator (asyncio)

---

## Key Insights from V2

### 1. Why V2 is Better Than V1

| Aspect | V1 (RSS) | V2 (Streams) | Winner |
|--------|----------|-------------|--------|
| **Speed** | 5-60 min delay | <5 seconds | V2 ✅ |
| **Data Source** | Stale RSS feeds | Real-time Twitter/Telegram | V2 ✅ |
| **Market Selection** | High-volume (crowds) | Niche <$500K (less competition) | V2 ✅ |
| **Classification Task** | "Estimate probability" | "Classify bullish/bearish?" | V2 ✅ |
| **Signal Quality** | LLM guesses on probability | LLM classifies sentiment | V2 ✅ |

**Core lesson:** LLMs are bad at probability estimation but GOOD at classification. V2 plays to LLM strengths.

### 2. The "Materiality" Innovation

Instead of asking Claude: *"What's the probability this resolves YES?"* (bad)

They ask: *"Does this news make YES more likely, NO more likely, or is it irrelevant?"* + *"Rate materiality 0-1"*

This breaks the problem into:
- **Direction** (bullish/bearish/neutral) — LLMs excel here
- **Magnitude** (materiality 0-1) — LLMs can calibrate this with feedback
- **Relevance** (does this even matter?) — Prevents false signals on unrelated news

### 3. Niche Market Strategy

**Why trade <$500K volume markets?**
- Sophisticated bots focus on high-volume markets
- Less liquidity = faster price movement on news
- Crowd is slower (retail traders, not quants)
- Your edge (fast news + classification) has more impact

**Implementation:**
```python
MAX_VOLUME_USD = 500000
MIN_VOLUME_USD = 1000

# Only trade markets in this band
markets = [m for m in all_markets 
           if MIN_VOLUME_USD < m.volume < MAX_VOLUME_USD]
```

### 4. Safety Rails

Defaults to **dry-run mode** with smart limits:
- `DRY_RUN = true` (override to false for live)
- `MAX_BET_USD = 25` (single position cap)
- `DAILY_LOSS_LIMIT_USD = 100` (pipeline halts)
- `MATERIALITY_THRESHOLD = 0.6` (don't act on weak signals)
- `EDGE_THRESHOLD = 0.10` (10% minimum edge)

### 5. Calibration Tracking

As markets resolve, system tracks:
- Did Claude's bullish classification match actual YES resolution?
- Accuracy by news source (Twitter vs Telegram vs RSS)
- Accuracy by market category (AI vs Politics vs Finance)
- Auto-adjusts confidence in future signals based on accuracy

This prevents overfitting to lucky trades.

---

## How Polyrec Could Adopt V2 Concepts

### Option A: Minimal Change (Low Risk, Quick Win)

**Add news-based market filtering to current polyrec:**

Current flow:
```
Fetch Markets → Generate Signals → Execute
```

Enhanced flow:
```
Monitor News Events
    ↓
Fetch Markets (add volume filter)
    ↓
Match news to market topics
    ↓
Generate Signals (weighted by news relevance)
    ↓
Execute
```

**Changes required:**
1. Add Twitter/Telegram stream monitoring (optional, can fallback to RSS)
2. Filter markets by volume: only $1K-$500K
3. Score signals higher if there's recent news about the market topic
4. Add materiality classification from Claude

**Estimated effort:** 2-3 hours
**Risk level:** Low (optional add-on, doesn't break existing logic)
**Capital required:** Only deploy during news spikes

---

### Option B: Medium Change (Balanced, Production-Ready)

**Full V2 pipeline but simplified for single-market trading:**

Current flow:
```
Check for markets → Wait for markets → Trade
```

V2-inspired flow:
```
Monitor news 24/7
    ↓
For each news event, classify with Claude
    ↓
Search Polymarket for related markets
    ↓
If market found + high materiality:
    - Size position using quarter-Kelly
    - Execute trade
    - Track outcome
    - Calibrate classifier
```

**Benefits:**
- Never idle (actively hunting for opportunities)
- Faster execution (news → trade in <5s)
- Better signal quality (Claude classifies, not estimates)
- Feedback loop (calibration improves over time)
- Natural market discovery (news reveals active markets)

**Changes required:**
1. Replace market-waiting loop with news-monitoring loop
2. Implement Claude classification (bullish/bearish/neutral + materiality)
3. Add market search/matching logic
4. Implement calibration tracking
5. Add quarter-Kelly position sizing

**Estimated effort:** 12-20 hours
**Risk level:** Medium (significant refactor, but structure is proven)
**Capital required:** Opportunistic, as markets emerge from news

---

### Option C: Full Pipeline (High-Impact, Maintenance-Heavy)

**Build complete V2 system as parallel track:**

Maintain both:
1. **polyrec_real.py** — Current strategy (market-waiting)
2. **pipeline.py** — V2 strategy (news-driven)

Run them in parallel, split capital, compare performance.

**Benefits:**
- De-risk both strategies
- A/B test news-driven vs. market-waiting
- Full calibration data on both
- Can swap between them based on market conditions

**Changes required:**
1. Implement full news_stream.py (Twitter + Telegram + RSS)
2. Implement full classifier.py (Claude + materiality + feedback)
3. Implement market matcher
4. Full async executor
5. Dashboard + calibration tracking

**Estimated effort:** 40-60 hours (1-2 weeks)
**Risk level:** High (large codebase, new tech debt)
**Capital required:** Full dual deployment

---

## Specific Features Worth Adopting

### 1. Event-Driven Architecture (Asyncio)

Their use of asyncio + event queues prevents blocking on slow operations.

**Current polyrec problem:** Blocking waits (time.sleep(300))
```python
while True:
    markets = fetch_real_markets()  # Blocks until done
    if not markets:
        time.sleep(300)  # Then sleeps
```

**V2 approach with asyncio:**
```python
async def monitor_news():
    async for event in news_stream:
        await handle_event(event)  # Non-blocking

async def monitor_markets():
    async for price_update in market_watcher:
        await handle_price(price_update)  # Non-blocking

# Both run concurrently
asyncio.gather(monitor_news(), monitor_markets())
```

**Benefit:** Can process multiple events in parallel instead of waiting for one to finish

---

### 2. Niche Market Filter

Their `MAX_VOLUME_USD = 500000` filter is brilliant.

**Why it works:**
- Reduces false positive signals (less noise on small markets)
- Your news edge has more impact
- Faster price movement = faster P&L
- Less sophisticated competition (retail traders, not quants)

**Add to polyrec:**
```python
def filter_niche_markets(markets):
    return [m for m in markets 
            if 1000 < m['volume_24h'] < 500000]
```

---

### 3. Materiality Scoring

Instead of Claude estimating probability, ask it to classify + rate impact.

**Current polyrec:** No Claude involved, hardcoded signals

**V2 approach:**
```python
def classify_news(news_event, market_question):
    prompt = f"""
    News: {news_event}
    Market: {market_question}
    
    1. Does this news make the market MORE likely to resolve YES, 
       MORE likely to resolve NO, or is it NOT RELEVANT?
    2. Rate materiality (0-1): How much should this move the price?
    
    Return JSON: {{"direction": "yes|no|neutral", "materiality": 0.0-1.0}}
    """
    
    response = claude.ask(prompt)
    return response
```

**Benefit:** Leverages Claude's strength (classification vs. probability)

---

### 4. Quarter-Kelly Sizing

Standard Kelly formula: `f = (p*b - q) / b`

Quarter-Kelly (safer): `f = Kelly / 4`

**Current polyrec:** Hardcoded fixed position size

**V2 approach:**
```python
def quarter_kelly_size(win_rate, avg_win, avg_loss, bankroll):
    if win_rate < 0.3:
        return 0  # Not tradeable
    
    kelly = (win_rate * avg_win - (1-win_rate) * avg_loss) / avg_win
    position_size = bankroll * kelly / 4  # Quarter-Kelly
    return min(position_size, MAX_BET_USD)
```

**Benefit:** Mathematically optimal sizing that accounts for edge strength

---

### 5. Calibration Tracking

Track classification accuracy and auto-adjust confidence.

**Current polyrec:** No feedback loop

**V2 approach:**
```python
class Calibrator:
    def __init__(self):
        self.trades = {}
    
    def record_trade(self, trade_id, direction, materiality, market_id):
        self.trades[trade_id] = {
            "direction": direction,  # yes/no/neutral
            "materiality": materiality,
            "market_id": market_id,
            "timestamp": now()
        }
    
    def on_market_resolve(self, market_id, resolution):
        trades = [t for t in self.trades.values() 
                  if t["market_id"] == market_id]
        
        for trade in trades:
            correct = (trade["direction"] == "yes") == resolution
            
            # Track accuracy by source, category, etc.
            self.accuracy[source].append(correct)
            
            # If accuracy drops, reduce confidence in that source
            if self.accuracy[source].mean() < 0.45:
                logger.warning(f"⚠️ Source {source} accuracy low, reducing confidence")
```

**Benefit:** Prevents overfitting, catches degradation in real-time

---

### 6. WebSocket Streaming (Instead of Polling)

Their `market_watcher.py` uses WebSocket for live price updates.

**Current polyrec:** Polling (fetch every 5 min, wait for response)

**V2 approach with WebSocket:**
```python
async def watch_markets():
    async with websockets.connect(POLYMARKET_WS) as ws:
        async for message in ws:
            # Price updates come instantly
            price = message["price"]
            market_id = message["market_id"]
            
            # Can react in real-time without waiting
            if should_execute(price, market_id):
                await execute_trade()
```

**Benefit:** Reacts to price changes instantly instead of waiting for next poll cycle

---

## Recommended Implementation Path

### Phase 1 (Week 1): Low-Risk Additions
**Effort:** 2-4 hours
- [ ] Add volume filtering to market selection
- [ ] Add materiality classification from Claude
- [ ] Test with dry-run mode only

### Phase 2 (Week 2-3): Core V2 Concepts
**Effort:** 12-20 hours
- [ ] Implement news stream monitoring (Twitter/Telegram optional)
- [ ] Add Claude classification (yes/no/neutral + materiality)
- [ ] Implement quarter-Kelly sizing
- [ ] Add calibration tracking

### Phase 3 (Weeks 4+): Full Pipeline
**Effort:** 40-60 hours
- [ ] Build complete async event loop
- [ ] Deploy WebSocket streaming
- [ ] Add live dashboard
- [ ] Run parallel A/B test with original polyrec

---

## Risk Assessment

| Change | Risk | Mitigation |
|--------|------|-----------|
| **News stream** | External dependency (Twitter/Telegram API) | Fallback to RSS, starts disabled |
| **Claude classification** | API costs if classifier is too aggressive | Dry-run mode, test thresholds first |
| **Market matching** | Could match wrong market to wrong news | Keyword matching + human review in dry-run |
| **Async refactor** | Complex code, harder to debug | Keep old version running in parallel |
| **Position sizing** | Quarter-Kelly could be too aggressive | Start with 1/16th Kelly as additional safety |

---

## Cost Analysis

### API Costs (V2 Pipeline)

**Per trade cycle:**
- News stream: ~0 (Twitter/Telegram free, RSS free)
- Market fetch: ~$0.002 (Polymarket API calls)
- Claude classification: ~$0.01 (per market classified)
- Order execution: $0 (Polymarket has no API fees)

**Expected per day:**
- Assume 20 signals/day
- Cost: 20 × $0.01 = $0.20/day
- Monthly: ~$6/month

**Much cheaper than current model strategy.**

---

## What NOT to Copy

### 1. Don't Copy Their Exact Risk Limits

They use:
- $25 max bet (assumes $10k+ bankroll)
- $100 daily loss limit (assumes $10k+ bankroll)

For $20 USDC bankroll:
- Max bet should be $1-2
- Daily loss limit should be $3-5

---

### 2. Don't Assume Twitter API Works for Your Use Case

Their system filters Twitter by keywords (OpenAI, Bitcoin, Fed rate, etc.). This works for their markets but may not work for Polymarket's niche predictions.

**Better approach:** Start with Telegram monitoring (more prediction-market-friendly communities)

---

### 3. Don't Over-Engineer Calibration Early

Calibration tracking requires resolved markets, which takes time. Don't build complex calibration logic until you have 30+ resolved markets to learn from.

---

## Summary: Changes We Could Implement

### Quick Wins (No Permission Needed, Just FYI)
1. **Market volume filtering** — Add MIN/MAX volume checks
2. **Materiality scoring** — Ask Claude for direction + impact, not just probability
3. **Niche-only trading** — Only trade <$500K volume markets

### Medium Changes (Need Your Approval)
1. **News-based market finding** — Monitor news, search for related markets (instead of waiting)
2. **Quarter-Kelly sizing** — Replace hardcoded position sizing with probabilistic formula
3. **Calibration tracking** — Start tracking classification accuracy as markets resolve

### Large Changes (Need Detailed Discussion)
1. **Full V2 pipeline** — Async event loop, WebSocket streaming, full news integration
2. **Parallel A/B testing** — Run V2 alongside current polyrec, compare performance
3. **Async refactor** — Move from polling to event-driven architecture

---

## Open Questions for You

1. **Market hunting vs. market waiting:** Do you want to actively hunt for news-driven markets, or wait for Polymarket to publish them?

2. **News sources:** Which sources matter for Polymarket predictions?
   - Twitter (noisy but fast)
   - Telegram (high-signal prediction communities)
   - RSS (slow but reliable)
   - Custom data feeds?

3. **Risk tolerance:** For a $20 bankroll, what's your max position size?
   - $1 (5% per trade)?
   - $2 (10% per trade)?
   - Other?

4. **Timeline:** How soon would you want to test V2 concepts?
   - This week (quick wins only)?
   - Next week (medium changes)?
   - Later (full pipeline)?

---

**Status:** Ready for discussion. Awaiting your approval before any implementation.
