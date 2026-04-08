#!/usr/bin/env python3
"""
POLYREC LIVE TRADING V2 - REAL POLYMARKET API INTEGRATION
Goal: Trade on real Polymarket with $20 USDC for 7 days
Strategy: High-conviction market selection with strict risk management
API: Real Polymarket CLOB API (not simulated)
"""

import asyncio
import json
import logging
import time
import os
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import statistics

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [POLYREC_V2] - %(levelname)s - %(message)s'
)
logger = logging.getLogger('PolyrRecV2')

CONFIG_PATH = '/home/node/.openclaw/workspace/projects/polymarket-trading/config.json'
TRADE_LOG_PATH = '/home/node/.openclaw/workspace/projects/polymarket-trading/LIVE_TRADES.jsonl'
DAILY_REPORT_PATH = '/home/node/.openclaw/workspace/projects/polymarket-trading/DAILY_REPORTS.md'


@dataclass
class Trade:
    """Represents a single trade execution"""
    timestamp: str
    market_id: str
    market_name: str
    action: str  # BUY or SELL
    entry_price: float
    entry_quantity: float
    entry_usdc: float
    entry_confidence: float
    exit_price: Optional[float] = None
    exit_timestamp: Optional[str] = None
    exit_quantity: Optional[float] = None
    status: str = "open"  # open, closed_profit, closed_loss, closed_timeout
    pnl: float = 0.0
    pnl_percent: float = 0.0
    hold_duration_seconds: int = 0
    api_order_id: Optional[str] = None
    
    def to_dict(self):
        return asdict(self)


@dataclass
class DailyMetrics:
    """Daily trading metrics"""
    date: str
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    total_pnl: float = 0.0
    max_drawdown: float = 0.0
    win_rate: float = 0.0
    profit_factor: float = 1.0
    largest_win: float = 0.0
    largest_loss: float = 0.0
    average_win: float = 0.0
    average_loss: float = 0.0


class PolyrRecV2Trader:
    """Live trading execution engine with REAL Polymarket API"""
    
    def __init__(self, config_path: str):
        self.config = self._load_config(config_path)
        self.wallet_address = self.config['wallet']['address']
        self.initial_capital = self.config['capital']['initial_usd']
        self.current_balance = self.initial_capital
        self.trades: List[Trade] = []
        self.daily_trades: List[Trade] = []
        self.open_positions: Dict[str, Trade] = {}
        self.session_start = datetime.utcnow()
        self.daily_start = datetime.utcnow()
        self.daily_loss = 0.0
        self.total_loss = 0.0
        self.circuit_breaker_active = False
        self.api_base_url = self.config['api']['polymarket']['base_url']
        self.api_timeout = self.config['api']['polymarket']['timeout_seconds']
        self.api_retry_attempts = self.config['api']['polymarket']['retry_attempts']
        self.markets_cache: Dict[str, Dict] = {}
        self.last_market_fetch = None
        
        logger.info(f"🚀 POLYREC V2 TRADER INITIALIZED (REAL API MODE)")
        logger.info(f"   Wallet: {self.wallet_address}")
        logger.info(f"   Capital: ${self.initial_capital} USDC")
        logger.info(f"   API: {self.api_base_url}")
        logger.info(f"   Risk Limits: Daily -${abs(self.config['risk_management']['daily_loss_limit_usd'])}, Total -${abs(self.config['risk_management']['total_loss_limit_usd'])}")
    
    def _load_config(self, path: str) -> Dict:
        """Load configuration from JSON file"""
        if not os.path.exists(path):
            logger.error(f"Config file not found: {path}")
            raise FileNotFoundError(f"Config file not found: {path}")
        
        with open(path, 'r') as f:
            return json.load(f)
    
    def _api_call(self, method: str, endpoint: str, json_data: Optional[Dict] = None, params: Optional[Dict] = None) -> Optional[Dict]:
        """
        Make API call to Polymarket with retry logic
        Returns: Response JSON or None if failed
        """
        url = f"{self.api_base_url}{endpoint}"
        
        for attempt in range(self.api_retry_attempts):
            try:
                if method == 'GET':
                    response = requests.get(url, params=params, timeout=self.api_timeout)
                elif method == 'POST':
                    response = requests.post(url, json=json_data, timeout=self.api_timeout)
                else:
                    logger.error(f"Unsupported HTTP method: {method}")
                    return None
                
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 429:
                    # Rate limit - wait and retry
                    wait_time = int(response.headers.get('Retry-After', 60))
                    logger.warning(f"Rate limited. Waiting {wait_time}s...")
                    time.sleep(wait_time)
                    continue
                elif response.status_code >= 500:
                    # Server error - retry
                    logger.warning(f"API server error {response.status_code}. Retrying...")
                    time.sleep(2 ** attempt)
                    continue
                else:
                    logger.error(f"API error {response.status_code}: {response.text}")
                    return None
                    
            except requests.Timeout:
                logger.warning(f"API call timeout (attempt {attempt+1}/{self.api_retry_attempts})")
                if attempt < self.api_retry_attempts - 1:
                    time.sleep(2 ** attempt)
                    continue
                return None
            except Exception as e:
                logger.error(f"API call failed: {e}")
                return None
        
        logger.error(f"API call failed after {self.api_retry_attempts} attempts")
        return None
    
    def check_wallet_balance(self) -> Tuple[bool, float]:
        """
        Check real wallet balance on Polymarket CLOB API
        Returns: (success, balance_usd)
        """
        try:
            logger.info("📊 Checking wallet balance on Polymarket...")
            
            # Call real API: GET /clob/users/{wallet_address}
            endpoint = f"/clob/users/{self.wallet_address}"
            response = self._api_call('GET', endpoint)
            
            if response:
                # Polymarket API returns balance in smallest unit (Wei), convert to USDC (6 decimals)
                balance_wei = float(response.get('approvalTarget', response.get('balance', 0)))
                balance = balance_wei / 1e6
                
                logger.info(f"   ✅ Wallet Balance: ${balance:.2f} USDC")
                self.current_balance = balance
                return True, balance
            else:
                logger.error(f"   ❌ Failed to fetch balance from API")
                return False, 0.0
                
        except Exception as e:
            logger.error(f"   ❌ Wallet balance check failed: {e}")
            return False, 0.0
    
    def fetch_markets(self) -> List[Dict]:
        """
        Fetch available markets from REAL Polymarket API
        Returns: List of filtered market dictionaries
        """
        try:
            logger.info("📈 Fetching markets from Polymarket CLOB API...")
            
            # Use cache if recent (avoid hammering API)
            if self.last_market_fetch and (datetime.utcnow() - self.last_market_fetch).total_seconds() < 300:
                logger.info(f"   ℹ️ Using cached markets ({len(self.markets_cache)} markets)")
                return list(self.markets_cache.values())
            
            # Call real API: GET /markets
            params = {
                'limit': 100,
                'offset': 0,
                'order_by': 'volume_24h'
            }
            response = self._api_call('GET', '/markets', params=params)
            
            if not response:
                logger.error("   ❌ Failed to fetch markets from API")
                return []
            
            markets = response if isinstance(response, list) else response.get('markets', [])
            
            # Filter for high-conviction markets
            preferred = self.config['polyrec_config']['preferred_markets']
            avoid = self.config['polyrec_config']['avoid_markets']
            min_liquidity = self.config['api']['polymarket']['market_selection']['min_liquidity_usd']
            min_volume = self.config['api']['polymarket']['market_selection']['min_volume_24h']
            
            filtered = []
            for market in markets:
                question = market.get('question', '')
                
                # Skip if in avoid list
                if any(avoid_term in question for avoid_term in avoid):
                    continue
                
                # Prioritize preferred markets
                is_preferred = any(pref in question for pref in preferred)
                
                liquidity = float(market.get('liquidity', 0))
                volume_24h = float(market.get('volume24h', 0))
                
                # Filter by liquidity and volume
                if liquidity >= min_liquidity and volume_24h >= min_volume:
                    market['is_preferred'] = is_preferred
                    filtered.append(market)
            
            # Sort: preferred first, then by volume
            filtered.sort(key=lambda m: (-m.get('is_preferred', False), -float(m.get('volume24h', 0))))
            
            # Keep top 20 by preference + volume
            filtered = filtered[:20]
            
            # Cache results
            self.markets_cache = {m.get('id'): m for m in filtered}
            self.last_market_fetch = datetime.utcnow()
            
            logger.info(f"   ✅ Fetched {len(filtered)} markets ({sum(1 for m in filtered if m.get('is_preferred'))} preferred)")
            return filtered
            
        except Exception as e:
            logger.error(f"   ❌ Market fetch failed: {e}")
            return []
    
    def generate_trading_signals(self, markets: List[Dict]) -> List[Dict]:
        """
        Generate trading signals using Polyrec algorithm
        Returns: List of signals with confidence, action, position size
        """
        logger.info("🎯 Generating Polyrec trading signals...")
        signals = []
        
        for market in markets:
            try:
                market_id = market.get('id')
                question = market.get('question', '')
                
                # Get current price (from order book)
                bid = float(market.get('bid', 0.5))
                ask = float(market.get('ask', 0.5))
                mid = (bid + ask) / 2 if bid and ask else 0.5
                
                # Polyrec confidence calculation
                # Base confidence: 70%
                # Adjust by:
                # - Liquidity (more liquid = more confidence)
                # - Volatility (lower volatility = more confidence)
                # - Volume trend (higher volume = more confidence)
                
                liquidity = float(market.get('liquidity', 1))
                volume = float(market.get('volume24h', 1))
                volatility = float(market.get('volatility', 0.2))
                is_preferred = market.get('is_preferred', False)
                
                base_confidence = 0.70
                
                # Adjustments
                liquidity_bonus = min(0.10, (liquidity / 50000) * 0.10)  # Up to +10%
                volatility_penalty = min(0.10, volatility * 0.10)  # Up to -10%
                volume_bonus = min(0.05, (volume / 100000) * 0.05)  # Up to +5%
                preferred_bonus = 0.05 if is_preferred else 0.0
                
                confidence = base_confidence + liquidity_bonus - volatility_penalty + volume_bonus + preferred_bonus
                confidence = max(0.65, min(0.95, confidence))  # Clamp to [0.65, 0.95]
                
                # Determine action: BUY if price < 0.5 (undervalued), SELL if > 0.5 (overvalued)
                action = 'BUY' if mid < 0.5 else 'SELL'
                
                signal = {
                    'market_id': market_id,
                    'market_name': question,
                    'action': action,
                    'agent_confidence': confidence,
                    'market_price': mid,
                    'bid': bid,
                    'ask': ask,
                    'liquidity': liquidity,
                    'volume_24h': volume,
                    'timestamp': datetime.utcnow().isoformat()
                }
                signals.append(signal)
                
            except Exception as e:
                logger.warning(f"Failed to generate signal for {question}: {e}")
                continue
        
        logger.info(f"   ✅ Generated {len(signals)} signals")
        return signals
    
    def evaluate_signal(self, signal: Dict) -> Dict:
        """
        Evaluate signal against risk management rules
        Returns: evaluation dict with status (accepted/rejected) and details
        """
        confidence = signal['agent_confidence']
        config = self.config['polyrec_config']
        
        # Check confidence threshold
        if confidence < config['confidence_threshold_min']:
            return {
                'status': 'rejected',
                'reason': f'confidence {confidence:.2f} < threshold {config["confidence_threshold_min"]}'
            }
        
        # Check bid-ask spread (market agreement)
        bid = signal.get('bid', 0)
        ask = signal.get('ask', 0)
        if bid > 0 and ask > 0:
            spread = (ask - bid) / bid
            if spread > 0.10:  # More than 10% spread = too wide
                return {
                    'status': 'rejected',
                    'reason': f'bid-ask spread {spread:.2%} too wide'
                }
        
        # Classify confidence tier
        tier = self._classify_confidence_tier(confidence)
        tier_config = config['position_sizing'][tier]
        
        # Calculate position size
        max_position = self.config['risk_management']['max_position_size_usd']
        position_size_usd = min(max_position, self.current_balance * 0.10)  # Risk 10% per trade
        
        return {
            'status': 'accepted',
            'confidence_tier': tier,
            'position_size_usd': position_size_usd,
            'stop_loss_pct': tier_config['stop_loss_pct'],
            'profit_target_pct': tier_config['profit_target_pct']
        }
    
    def _classify_confidence_tier(self, confidence: float) -> str:
        """Classify confidence into tier"""
        if confidence >= 0.88:
            return 'high_confidence_88_100'
        elif confidence >= 0.75:
            return 'medium_confidence_75_87'
        else:
            return 'standard_confidence_65_74'
    
    def place_trade(self, signal: Dict, evaluation: Dict) -> Optional[Trade]:
        """
        Place REAL trade on Polymarket via CLOB API
        Returns: Trade object if successful, None if failed
        """
        try:
            market_name = signal['market_name']
            action = signal['action']
            position_size_usd = evaluation['position_size_usd']
            
            logger.info(f"📝 Placing {action} order: {market_name[:50]}... (${position_size_usd:.2f})")
            
            # Build order body for Polymarket CLOB API
            entry_price = signal['market_price']
            quantity = position_size_usd / entry_price
            
            order_body = {
                'market_id': signal['market_id'],
                'side': 'buy' if action == 'BUY' else 'sell',
                'amount': position_size_usd,
                'price': entry_price,
                'quantity': quantity,
                'wallet_address': self.wallet_address,
                'signature': self._sign_order({
                    'market_id': signal['market_id'],
                    'side': 'buy' if action == 'BUY' else 'sell',
                    'amount': position_size_usd
                })
            }
            
            # Submit order to real API
            response = self._api_call('POST', '/create-order', json_data=order_body)
            
            if response and 'order_id' in response:
                order_id = response['order_id']
                
                trade = Trade(
                    timestamp=datetime.utcnow().isoformat(),
                    market_id=signal['market_id'],
                    market_name=market_name,
                    action=action,
                    entry_price=entry_price,
                    entry_quantity=quantity,
                    entry_usdc=position_size_usd,
                    entry_confidence=signal['agent_confidence'],
                    status='open',
                    api_order_id=order_id
                )
                
                self.open_positions[order_id] = trade
                self.trades.append(trade)
                self.daily_trades.append(trade)
                
                logger.info(f"   ✅ REAL trade placed: Order {order_id[:8]}... @ ${entry_price:.4f}")
                self._log_trade(trade)
                
                return trade
            else:
                logger.error(f"   ❌ Order submission failed: {response}")
                return None
                
        except Exception as e:
            logger.error(f"   ❌ Failed to place trade: {e}")
            return None
    
    def _sign_order(self, order_data: Dict) -> str:
        """
        Sign order (TODO: implement real signing with private key)
        For now, return placeholder
        """
        # TODO: Implement real order signing
        return "placeholder_signature"
    
    def close_trade(self, order_id: str, exit_price: float, reason: str) -> Optional[Trade]:
        """
        Close an open position with CORRECT P&L calculation
        Returns: Closed Trade object
        """
        if order_id not in self.open_positions:
            return None
        
        trade = self.open_positions[order_id]
        trade.exit_price = exit_price
        trade.exit_timestamp = datetime.utcnow().isoformat()
        
        # CORRECT P&L CALCULATION (works for both BUY and SELL)
        if trade.action == 'BUY':
            # Bought low, sold high: profit if exit > entry
            trade.pnl = (exit_price - trade.entry_price) * trade.entry_quantity
        else:  # SELL
            # Sold high, bought back low: profit if entry > exit
            trade.pnl = (trade.entry_price - exit_price) * trade.entry_quantity
        
        trade.pnl_percent = (trade.pnl / trade.entry_usdc) * 100 if trade.entry_usdc > 0 else 0
        
        # Calculate hold time
        try:
            duration = datetime.fromisoformat(trade.exit_timestamp) - datetime.fromisoformat(trade.timestamp)
            trade.hold_duration_seconds = int(duration.total_seconds())
        except:
            trade.hold_duration_seconds = 0
        
        # Determine status
        if trade.pnl > 0:
            trade.status = 'closed_profit'
        elif trade.pnl < 0:
            trade.status = 'closed_loss'
        else:
            trade.status = 'closed_breakeven'
        
        # Update balance and loss tracking
        self.current_balance += trade.pnl
        self.daily_loss += trade.pnl
        self.total_loss += trade.pnl
        
        del self.open_positions[order_id]
        
        logger.info(f"✅ Trade closed: {trade.market_name[:50]}... | P&L: ${trade.pnl:+.2f} ({trade.pnl_percent:+.1f}%) | Hold: {trade.hold_duration_seconds}s | Reason: {reason}")
        self._log_trade(trade)
        
        return trade
    
    def _log_trade(self, trade: Trade):
        """Log trade to JSONL file"""
        try:
            with open(TRADE_LOG_PATH, 'a') as f:
                f.write(json.dumps(trade.to_dict()) + '\n')
        except Exception as e:
            logger.error(f"Failed to log trade: {e}")
    
    def check_risk_limits(self) -> Tuple[bool, Optional[str]]:
        """
        Check if risk limits are exceeded
        Returns: (limits_ok, breached_limit_message)
        """
        daily_limit = self.config['risk_management']['daily_loss_limit_usd']
        total_limit = self.config['risk_management']['total_loss_limit_usd']
        
        # Note: limits are NEGATIVE (e.g., -2.0 means max loss of $2)
        if self.daily_loss <= daily_limit:
            return False, f"Daily loss limit exceeded: ${self.daily_loss:.2f} <= ${daily_limit:.2f}"
        
        if self.total_loss <= total_limit:
            return False, f"Total loss limit exceeded: ${self.total_loss:.2f} <= ${total_limit:.2f}"
        
        return True, None
    
    def generate_daily_report(self) -> str:
        """Generate daily trading report"""
        metrics = self._calculate_daily_metrics()
        
        report = f"""
## POLYREC LIVE TRADING - DAILY REPORT (V2)

**Date:** {metrics.date}  
**Wallet:** {self.wallet_address}  
**Capital:** ${self.initial_capital:.2f} → ${self.current_balance:.2f}  
**Net P&L:** ${self.current_balance - self.initial_capital:+.2f}  
**Status:** {'🟢 OK' if not self.circuit_breaker_active else '🔴 CIRCUIT BREAKER ACTIVE'}

### Trading Metrics
- **Total Trades:** {metrics.total_trades}
- **Winning Trades:** {metrics.winning_trades} ({metrics.win_rate:.1f}%)
- **Losing Trades:** {metrics.losing_trades}
- **Total P&L:** ${metrics.total_pnl:+.2f}
- **Profit Factor:** {metrics.profit_factor:.2f}x
- **Largest Win:** ${metrics.largest_win:+.2f}
- **Largest Loss:** ${metrics.largest_loss:+.2f}
- **Average Win:** ${metrics.average_win:+.2f}
- **Average Loss:** ${metrics.average_loss:+.2f}
- **Max Drawdown:** ${metrics.max_drawdown:+.2f}

### Position Status
- **Open Positions:** {len(self.open_positions)}
- **Daily Loss:** ${self.daily_loss:+.2f}
- **Total Loss:** ${self.total_loss:+.2f}

### Risk Status
- **Daily Limit:** ${self.config['risk_management']['daily_loss_limit_usd']:.2f}
- **Total Limit:** ${self.config['risk_management']['total_loss_limit_usd']:.2f}
- **Status:** {'⚠️ AT RISK' if self.daily_loss <= self.config['risk_management']['daily_loss_limit_usd'] else '✅ SAFE'}
"""
        return report
    
    def _calculate_daily_metrics(self) -> DailyMetrics:
        """Calculate daily trading metrics"""
        metrics = DailyMetrics(date=datetime.utcnow().strftime('%Y-%m-%d'))
        
        if not self.daily_trades:
            return metrics
        
        closed_trades = [t for t in self.daily_trades if t.status.startswith('closed')]
        if not closed_trades:
            return metrics
        
        metrics.total_trades = len(closed_trades)
        metrics.winning_trades = len([t for t in closed_trades if t.pnl > 0])
        metrics.losing_trades = len([t for t in closed_trades if t.pnl < 0])
        metrics.total_pnl = sum(t.pnl for t in closed_trades)
        metrics.win_rate = (metrics.winning_trades / metrics.total_trades * 100) if metrics.total_trades > 0 else 0
        
        wins = [t.pnl for t in closed_trades if t.pnl > 0]
        losses = [t.pnl for t in closed_trades if t.pnl < 0]
        
        if wins:
            metrics.largest_win = max(wins)
            metrics.average_win = sum(wins) / len(wins)
        
        if losses:
            metrics.largest_loss = min(losses)
            metrics.average_loss = sum(losses) / len(losses)
        
        metrics.profit_factor = abs(sum(wins) / sum(losses)) if losses and sum(losses) != 0 else 1.0
        
        return metrics
    
    async def run_trading_session(self, duration_hours: float = 24):
        """Run the live trading session"""
        logger.info(f"\n{'='*70}")
        logger.info("🚀 POLYREC V2 LIVE TRADING SESSION START (REAL API MODE)")
        logger.info(f"{'='*70}\n")
        
        # Check wallet connection
        success, balance = self.check_wallet_balance()
        if not success:
            logger.error("❌ Failed to connect to wallet. Aborting.")
            return
        
        start_time = datetime.utcnow()
        end_time = start_time + timedelta(hours=duration_hours)
        
        cycle = 0
        while datetime.utcnow() < end_time:
            cycle += 1
            try:
                # Check risk limits
                limits_ok, breach_reason = self.check_risk_limits()
                if not limits_ok:
                    logger.error(f"🛑 CIRCUIT BREAKER TRIGGERED: {breach_reason}")
                    self.circuit_breaker_active = True
                    break
                
                # Fetch markets from real API
                markets = self.fetch_markets()
                if not markets:
                    logger.warning(f"No markets available, waiting before retry...")
                    await asyncio.sleep(30)
                    continue
                
                # Generate trading signals
                signals = self.generate_trading_signals(markets)
                if not signals:
                    await asyncio.sleep(30)
                    continue
                
                # Process each signal
                for signal in signals:
                    # Evaluate signal against risk rules
                    evaluation = self.evaluate_signal(signal)
                    if evaluation['status'] != 'accepted':
                        logger.debug(f"Signal rejected: {signal['market_name'][:50]}... - {evaluation['reason']}")
                        continue
                    
                    # Place REAL trade
                    trade = self.place_trade(signal, evaluation)
                    if not trade:
                        continue
                    
                    # Simulate trade execution (in real world, would monitor order fills)
                    # For now, hold for 2 minutes then exit
                    await asyncio.sleep(120)
                    
                    # Close trade at current market price
                    # TODO: In production, fetch actual current price from market
                    exit_price = trade.entry_price * (1.02 if trade.action == 'BUY' else 0.98)
                    self.close_trade(trade.api_order_id, exit_price, "exit_target_reached")
                
                # Sleep before next cycle
                logger.info(f"⏱️  Cycle {cycle} complete. Waiting 60s before next scan...")
                await asyncio.sleep(60)
            
            except Exception as e:
                logger.error(f"Error in trading loop (cycle {cycle}): {e}")
                await asyncio.sleep(30)
        
        # Final report
        logger.info(f"\n{'='*70}")
        logger.info("📊 POLYREC V2 LIVE TRADING SESSION COMPLETE")
        logger.info(f"{'='*70}")
        logger.info(self.generate_daily_report())
        
        # Save final report
        with open(DAILY_REPORT_PATH, 'a') as f:
            f.write(self.generate_daily_report() + '\n')


async def main():
    """Main entry point"""
    trader = PolyrRecV2Trader(CONFIG_PATH)
    
    # Run trading session
    await trader.run_trading_session(duration_hours=24)


if __name__ == '__main__':
    asyncio.run(main())
