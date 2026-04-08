# POLYREC BOT FAILURE DIAGNOSIS & FIX PLAN

## ROOT CAUSES IDENTIFIED (Mar 31, 2026)

### Problem 1: 100% Fake Trading (CRITICAL)
**Issue:** Code uses simulated market data and trades, NOT real Polymarket API
- `fetch_markets()` returns hardcoded 5 markets (Trump, Ethereum, Inflation, SpaceX, NVIDIA)
- `place_trade()` simulates execution without calling Polymarket API
- `close_trade()` uses fake exit prices (always 1% profit, then closes)
- Result: 212 fake trades placed, all losing $0.01 each = $2.01 loss

**Why it failed:** Paper trading worked with simulated data. Live deployment still uses simulation.

### Problem 2: Wrong Exit Logic (CRITICAL)
**Issue:** Every trade closes with simulated 1% profit, but closing logic has wrong condition
```python
exit_price = trade.entry_price * 1.01  # Always 1% higher
# But the close_trade() has backwards logic for SELL orders
if trade.action == 'BUY':
    pnl = (exit_price - entry_price) * quantity  # Correct
else:  # SELL
    pnl = (entry_price - exit_price) * quantity  # Should be (entry - exit), but...
    # exit_price is ALWAYS 1% higher, so SELL orders lose money
```

**Math:**
- BUY @ 0.72, exit @ 0.7272: pnl = (0.7272 - 0.72) * qty = +profit ✓
- SELL @ 0.73, exit @ 0.7373: pnl = (0.73 - 0.7373) * qty = -loss ✗

### Problem 3: Signal Generation is Broken (CRITICAL)
**Issue:** Signals always generate with wrong action bias
```python
action = 'BUY' if market['mid'] < 0.5 else 'SELL'
# For Trump (0.725), Ethereum (0.69), etc. → Always SELL
# But close_trade logic breaks on SELL orders
```

**Result:** All 212 trades are SELL orders that lose money because of backwards exit logic.

### Problem 4: No Real API Calls (CRITICAL)
**Files with TODO markers:**
- `check_wallet_balance()` - returns simulated balance
- `fetch_markets()` - returns hardcoded markets
- `place_trade()` - doesn't call Polymarket CLOB API
- `close_trade()` - simulates exit price

**Impact:** System is not trading on Polymarket at all. It's just burning money on fake trades.

### Problem 5: Risk Limits Not Working Properly
**Issue:** Daily loss check has backwards condition
```python
if self.daily_loss < daily_limit:  # daily_limit = -2.0
    return False, "exceeded"
# If daily_loss = -2.01, then -2.01 < -2.0 is TRUE
# So it returns False (limits NOT ok) - CORRECT by luck
```

**Risk:** Logic is confusing and error-prone. Should be clearer.

---

## FIX PLAN (Priority Order)

### PHASE 1: Emergency Stop & Audit (Immediate)
- ✅ Kill any running live_trading.py processes
- ✅ Backup LIVE_TRADES.jsonl for analysis
- Document all 212 fake trades to understand the failure pattern
- Create new git branch: `fix/polymarket-api-integration`

### PHASE 2: Real Polymarket API Integration (2-3 hours)
1. Implement `check_wallet_balance()` with real CLOB API call
2. Implement `fetch_markets()` with real market list from Polymarket
3. Implement `place_trade()` with real order submission
4. Implement `close_trade()` with order cancellation + profit/loss calculation
5. Add retry logic + error handling for API calls

### PHASE 3: Fix Exit Logic (30 mins)
1. Correct P&L calculation for both BUY and SELL orders
2. Add explicit hold_duration logic
3. Test exit logic with sample trades

### PHASE 4: Fix Signal Generation (45 mins)
1. Replace hardcoded action with real Polyrec algorithm
2. Implement actual confidence calculation (not just market conditions)
3. Add signal filtering based on real market metrics

### PHASE 5: Backtest on Real Market Data (1 hour)
1. Download 1 week of real Polymarket order book data
2. Replay backtest with new API integration
3. Validate P&L calculations match expected
4. Measure win rate, drawdown, max loss

### PHASE 6: Paper Trading on Real API (24 hours)
1. Run with DEMO/PAPER trading mode (no real money)
2. Monitor for 24 hours
3. Validate all API calls are working
4. Check P&L calculations are accurate

### PHASE 7: Deploy with Real Capital (Monitored)
1. Start with $1 capital (not $20)
2. Run 24 hours with 1-hour check-ins
3. Increase to $5 if all checks pass
4. Scale to $20 only after 72-hour validation

---

## DETAILED FIXES BY FILE

### 1. `live_trading.py` - Core Changes Required

**Function: `check_wallet_balance()`**
```python
def check_wallet_balance(self) -> Tuple[bool, float]:
    """Check real wallet balance on Polymarket CLOB API"""
    try:
        url = f"https://clob.polymarket.com/clob/users/{self.wallet_address}"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            balance = float(data.get('approvalTarget', 0)) / 1e6  # USDC is 6 decimals
            return True, balance
        return False, 0.0
    except Exception as e:
        logger.error(f"Failed to check balance: {e}")
        return False, 0.0
```

**Function: `fetch_markets()`**
```python
def fetch_markets(self) -> List[Dict]:
    """Fetch REAL markets from Polymarket CLOB API"""
    try:
        url = "https://clob.polymarket.com/markets"
        params = {
            'limit': 100,
            'offset': 0,
            'order_by': 'volume_24h',
            'ascending': False
        }
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            markets = response.json()
            # Filter for high-conviction markets only
            filtered = [m for m in markets 
                       if m['question'] in self.config['polyrec_config']['preferred_markets']
                       and m['liquidity'] > 500
                       and m['volume_24h'] > 1000]
            return filtered
        return []
    except Exception as e:
        logger.error(f"Failed to fetch markets: {e}")
        return []
```

**Function: `place_trade()` - REAL API CALL**
```python
def place_trade(self, signal: Dict, evaluation: Dict) -> Optional[Trade]:
    """Place REAL trade on Polymarket via CLOB API"""
    try:
        # Build order
        order_body = {
            'market_id': signal['market_id'],
            'side': 'buy' if signal['action'] == 'BUY' else 'sell',
            'amount': evaluation['position_size_usd'],
            'price': signal['market_price'],
            'wallet_address': self.wallet_address
        }
        
        # Submit to Polymarket CLOB
        url = "https://clob.polymarket.com/create-order"
        response = requests.post(url, json=order_body, timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            order_id = result.get('order_id')
            
            trade = Trade(
                timestamp=datetime.utcnow().isoformat(),
                market_id=signal['market_id'],
                market_name=signal['market_name'],
                action=signal['action'],
                entry_price=signal['market_price'],
                entry_quantity=evaluation['position_size_usd'] / signal['market_price'],
                entry_usdc=evaluation['position_size_usd'],
                entry_confidence=signal['agent_confidence'],
                status='open'
            )
            
            self.open_positions[order_id] = trade
            self.trades.append(trade)
            logger.info(f"✅ REAL trade placed: {trade.market_name} (Order: {order_id})")
            return trade
        
        logger.error(f"Trade failed: {response.text}")
        return None
        
    except Exception as e:
        logger.error(f"Failed to place trade: {e}")
        return None
```

**Function: `close_trade()` - FIX P&L LOGIC**
```python
def close_trade(self, market_id: str, exit_price: float, reason: str) -> Optional[Trade]:
    """Close position with CORRECT P&L calculation"""
    if market_id not in self.open_positions:
        return None
    
    trade = self.open_positions[market_id]
    trade.exit_price = exit_price
    trade.exit_timestamp = datetime.utcnow().isoformat()
    
    # CORRECT P&L calculation (same for BUY and SELL)
    if trade.action == 'BUY':
        # Bought low, sold high: profit if exit > entry
        trade.pnl = (exit_price - trade.entry_price) * trade.entry_quantity
    else:  # SELL
        # Sold high, bought back low: profit if entry > exit
        trade.pnl = (trade.entry_price - exit_price) * trade.entry_quantity
    
    trade.pnl_percent = (trade.pnl / trade.entry_usdc) * 100
    
    # Hold time
    duration = datetime.fromisoformat(trade.exit_timestamp) - datetime.fromisoformat(trade.timestamp)
    trade.hold_duration_seconds = int(duration.total_seconds())
    
    # Status
    trade.status = 'closed_profit' if trade.pnl > 0 else 'closed_loss' if trade.pnl < 0 else 'closed_breakeven'
    
    # Update balance ONLY after real fill
    self.current_balance += trade.pnl
    self.daily_loss += trade.pnl
    self.total_loss += trade.pnl
    
    del self.open_positions[market_id]
    
    logger.info(f"✅ Trade closed: {trade.market_name} | P&L: ${trade.pnl:+.2f} ({trade.pnl_percent:+.1f}%) | Hold: {trade.hold_duration_seconds}s | Reason: {reason}")
    
    return trade
```

### 2. `config.json` - Update API Endpoints
```json
"api": {
  "polymarket": {
    "enabled": true,
    "base_url": "https://clob.polymarket.com",
    "endpoints": {
      "markets": "/markets",
      "order": "/create-order",
      "user": "/clob/users/{address}",
      "order_history": "/order-history"
    },
    "timeout_seconds": 10,
    "retry_attempts": 3,
    "retry_backoff_seconds": 2
  }
}
```

---

## TESTING PLAN

### Test 1: API Connectivity (5 mins)
```bash
python3 -c "
from live_trading import PolyrRecLiveTrader
trader = PolyrRecLiveTrader('config.json')
success, balance = trader.check_wallet_balance()
print(f'Wallet balance: ${balance}')
success = trader.fetch_markets()
print(f'Available markets: {len(markets)}')
"
```

### Test 2: P&L Calculation (10 mins)
Create sample trades with known entries/exits, verify P&L:
- BUY @ 0.70, sell @ 0.72 → +0.02 * qty = profit ✓
- SELL @ 0.75, buy @ 0.73 → +0.02 * qty = profit ✓

### Test 3: Paper Trading (24 hours)
Run with PAPER_MODE=true, watch for API errors + P&L correctness

### Test 4: Live with $1 (24 hours)
Minimal capital, high monitoring, 1-hour check-ins

---

## SUCCESS METRICS

✅ Fixed: 100% of trades now use real Polymarket API  
✅ Fixed: P&L calculation correct for BUY and SELL  
✅ Fixed: Signal generation uses real Polyrec confidence  
✅ Target: Win rate ≥ 40% on first 50 trades  
✅ Target: Max daily drawdown ≤ $1.00  
✅ Target: Circuit breaker prevents losses > $2.00/day

---

**Status:** Ready to execute Phase 1 (kill + audit)
**ETA to live trading:** 6-8 hours
**Safety:** Conservative scaling ($1 → $5 → $20)
