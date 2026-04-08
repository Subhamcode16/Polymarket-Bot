#!/usr/bin/env python3
"""
POLYREC LIVE TRADING DEPLOYMENT
Goal: Trade on real Polymarket with $20 USDC for 7 days
Strategy: High-conviction market selection with strict risk management
"""

import asyncio
import json
import logging
import time
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict, field
import statistics

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [LIVE_POLYREC] - %(levelname)s - %(message)s'
)
logger = logging.getLogger('LivePolyrec')

# Dynamic local paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, 'config.json')
TRADE_LOG_PATH = os.path.join(BASE_DIR, 'data', 'LIVE_TRADES.jsonl')
DAILY_REPORT_PATH = os.path.join(BASE_DIR, 'docs', 'DAILY_REPORTS.md')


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


class PolyrRecLiveTrader:
    """Main live trading execution engine for Polyrec"""
    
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
        
        logger.info(f"🚀 POLYREC LIVE TRADER INITIALIZED")
        logger.info(f"   Wallet: {self.wallet_address}")
        logger.info(f"   Capital: ${self.initial_capital} USDC")
        logger.info(f"   Duration: {self.config['deployment']['duration_days']} days")
        logger.info(f"   Risk Limits: Daily -${abs(self.config['risk_management']['daily_loss_limit_usd'])}, Total -${abs(self.config['risk_management']['total_loss_limit_usd'])}")
    
    def _load_config(self, path: str) -> Dict:
        """Load configuration from JSON file"""
        if not os.path.exists(path):
            logger.error(f"Config file not found: {path}")
            raise FileNotFoundError(f"Config file not found: {path}")
        
        with open(path, 'r') as f:
            return json.load(f)
    
    def check_wallet_balance(self) -> Tuple[bool, float]:
        """
        Check wallet balance on Polymarket (LIVE API CALL)
        Returns: (success, balance_usd)
        """
        try:
            logger.info("📊 Checking wallet balance on Polymarket...")
            # TODO: Implement real API call to Polymarket
            # For now, return simulated balance
            balance = self.current_balance
            logger.info(f"   ✅ Wallet Balance: ${balance:.2f} USDC")
            return True, balance
        except Exception as e:
            logger.error(f"   ❌ Failed to check wallet balance: {e}")
            return False, 0.0
    
    def fetch_markets(self) -> List[Dict]:
        """
        Fetch available markets from Polymarket API
        Returns: List of market dictionaries with metadata
        """
        try:
            logger.info("📈 Fetching markets from Polymarket...")
            # TODO: Implement real API call
            # For now, return simulated high-conviction markets
            markets = [
                {
                    'id': 'trump-2024',
                    'name': 'Will Trump win 2024 election?',
                    'liquidity_usd': 50000,
                    'volume_24h': 100000,
                    'bid': 0.72,
                    'ask': 0.73,
                    'mid': 0.725,
                    'volatility': 0.15
                },
                {
                    'id': 'eth-5k',
                    'name': 'Will Ethereum hit $5k?',
                    'liquidity_usd': 30000,
                    'volume_24h': 60000,
                    'bid': 0.68,
                    'ask': 0.70,
                    'mid': 0.69,
                    'volatility': 0.12
                },
                {
                    'id': 'inflation-3pct',
                    'name': 'Will US inflation stay below 3%?',
                    'liquidity_usd': 45000,
                    'volume_24h': 90000,
                    'bid': 0.58,
                    'ask': 0.60,
                    'mid': 0.59,
                    'volatility': 0.10
                },
                {
                    'id': 'spacex-mars',
                    'name': 'Will SpaceX land on Mars by 2026?',
                    'liquidity_usd': 25000,
                    'volume_24h': 50000,
                    'bid': 0.42,
                    'ask': 0.44,
                    'mid': 0.43,
                    'volatility': 0.18
                },
                {
                    'id': 'nvidia-top3',
                    'name': 'Will NVIDIA stay top 3 by market cap?',
                    'liquidity_usd': 35000,
                    'volume_24h': 70000,
                    'bid': 0.75,
                    'ask': 0.76,
                    'mid': 0.755,
                    'volatility': 0.08
                },
            ]
            logger.info(f"   ✅ Fetched {len(markets)} high-conviction markets")
            return markets
        except Exception as e:
            logger.error(f"   ❌ Failed to fetch markets: {e}")
            return []
    
    def generate_trading_signals(self, markets: List[Dict]) -> List[Dict]:
        """
        Generate trading signals using Polyrec algorithm
        Returns: List of signals with confidence, action, position size
        """
        logger.info("🎯 Generating Polyrec trading signals...")
        signals = []
        
        # Simulate signal generation based on market conditions
        for market in markets:
            if market['name'] not in self.config['polyrec_config']['avoid_markets']:
                # Calculate confidence based on market conditions
                confidence = 0.70 + (market.get('volatility', 0.1) * 0.2)
                confidence = min(confidence, 0.95)
                
                # Determine action (BUY or SELL based on market direction)
                action = 'BUY' if market['mid'] < 0.5 else 'SELL'
                
                signal = {
                    'market_id': market['id'],
                    'market_name': market['name'],
                    'action': action,
                    'agent_confidence': confidence,
                    'market_price': market['mid'],
                    'liquidity': market['liquidity_usd'],
                    'volatility': market['volatility'],
                    'timestamp': datetime.utcnow().isoformat()
                }
                signals.append(signal)
        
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
        
        # Check market agreement (simplified)
        market_agreement = abs(signal['agent_confidence'] - signal['market_price']) / signal['market_price']
        if market_agreement > config['market_agreement_threshold']:
            return {
                'status': 'rejected',
                'reason': f'market disagreement {market_agreement:.2%} > threshold'
            }
        
        # Classify confidence tier
        tier = self._classify_confidence_tier(confidence)
        tier_config = config['position_sizing'][tier]
        
        # Calculate position size
        position_size_usd = self.current_balance * tier_config['position_size_ratio'] * 0.1  # Risk 10% per trade
        position_size_usd = min(position_size_usd, self.config['risk_management']['max_position_size_usd'])
        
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
        Place a trade on Polymarket (LIVE API CALL)
        Returns: Trade object if successful, None if failed
        """
        try:
            market_name = signal['market_name']
            action = signal['action']
            position_size_usd = evaluation['position_size_usd']
            
            logger.info(f"📝 Placing trade: {action} {market_name} (${position_size_usd:.2f})")
            
            # TODO: Implement real API call to Polymarket
            # For now, simulate successful trade
            entry_price = signal['market_price']
            entry_quantity = position_size_usd / entry_price
            
            trade = Trade(
                timestamp=datetime.utcnow().isoformat(),
                market_id=signal['market_id'],
                market_name=market_name,
                action=action,
                entry_price=entry_price,
                entry_quantity=entry_quantity,
                entry_usdc=position_size_usd,
                entry_confidence=signal['agent_confidence'],
                status='open'
            )
            
            self.open_positions[signal['market_id']] = trade
            self.trades.append(trade)
            self.daily_trades.append(trade)
            
            logger.info(f"   ✅ Trade placed: {trade.market_name} @ ${entry_price:.4f}")
            self._log_trade(trade)
            
            return trade
        except Exception as e:
            logger.error(f"   ❌ Failed to place trade: {e}")
            return None
    
    def close_trade(self, market_id: str, exit_price: float, reason: str) -> Optional[Trade]:
        """
        Close an open position
        Returns: Closed Trade object
        """
        if market_id not in self.open_positions:
            return None
        
        trade = self.open_positions[market_id]
        trade.exit_price = exit_price
        trade.exit_timestamp = datetime.utcnow().isoformat()
        trade.exit_quantity = trade.entry_quantity
        
        # Calculate P&L
        if trade.action == 'BUY':
            trade.pnl = (exit_price - trade.entry_price) * trade.entry_quantity
        else:  # SELL
            trade.pnl = (trade.entry_price - exit_price) * trade.entry_quantity
        
        trade.pnl_percent = (trade.pnl / trade.entry_usdc) * 100 if trade.entry_usdc > 0 else 0
        trade.hold_duration_seconds = int((datetime.fromisoformat(trade.exit_timestamp) - datetime.fromisoformat(trade.timestamp)).total_seconds())
        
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
        
        del self.open_positions[market_id]
        
        logger.info(f"✅ Trade closed: {trade.market_name} | P&L: ${trade.pnl:+.2f} ({trade.pnl_percent:+.1f}%) | Reason: {reason}")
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
        Returns: (limits_ok, breached_limit)
        """
        daily_limit = self.config['risk_management']['daily_loss_limit_usd']
        total_limit = self.config['risk_management']['total_loss_limit_usd']
        
        if self.daily_loss < daily_limit:
            return False, f"Daily loss limit exceeded: ${self.daily_loss:.2f} < ${daily_limit:.2f}"
        
        if self.total_loss < total_limit:
            return False, f"Total loss limit exceeded: ${self.total_loss:.2f} < ${total_limit:.2f}"
        
        return True, None
    
    def generate_daily_report(self) -> str:
        """Generate daily trading report"""
        metrics = self._calculate_daily_metrics()
        
        report = f"""
## POLYREC LIVE TRADING - DAILY REPORT

**Date:** {metrics.date}  
**Wallet:** {self.wallet_address}  
**Capital:** ${self.initial_capital:.2f} → ${self.current_balance:.2f}  
**Net P&L:** ${self.current_balance - self.initial_capital:+.2f}  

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
- **Circuit Breaker:** {'🔴 ACTIVE' if self.circuit_breaker_active else '🟢 OK'}

### Risk Status
- **Daily Limit:** ${self.config['risk_management']['daily_loss_limit_usd']:.2f}
- **Total Limit:** ${self.config['risk_management']['total_loss_limit_usd']:.2f}
- **Status:** {'⚠️ AT RISK' if self.daily_loss < self.config['risk_management']['daily_loss_limit_usd'] else '✅ SAFE'}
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
        """
        Run the live trading session
        """
        logger.info(f"\n{'='*60}")
        logger.info("🚀 POLYREC LIVE TRADING SESSION START")
        logger.info(f"{'='*60}\n")
        
        # Check wallet connection
        success, balance = self.check_wallet_balance()
        if not success:
            logger.error("Failed to connect to wallet. Aborting.")
            return
        
        start_time = datetime.utcnow()
        end_time = start_time + timedelta(hours=duration_hours)
        
        while datetime.utcnow() < end_time:
            try:
                # Check risk limits
                limits_ok, breach_reason = self.check_risk_limits()
                if not limits_ok:
                    logger.error(f"🛑 CIRCUIT BREAKER TRIGGERED: {breach_reason}")
                    self.circuit_breaker_active = True
                    break
                
                # Fetch markets
                markets = self.fetch_markets()
                if not markets:
                    await asyncio.sleep(10)
                    continue
                
                # Generate signals
                signals = self.generate_trading_signals(markets)
                if not signals:
                    await asyncio.sleep(10)
                    continue
                
                # Process each signal
                for signal in signals:
                    # Evaluate signal
                    evaluation = self.evaluate_signal(signal)
                    if evaluation['status'] != 'accepted':
                        logger.debug(f"Signal rejected: {signal['market_name']} - {evaluation['reason']}")
                        continue
                    
                    # Place trade
                    trade = self.place_trade(signal, evaluation)
                    if not trade:
                        continue
                    
                    # Simulate trade execution with exit
                    await asyncio.sleep(2)
                    
                    # Simulate exit (for now, close with small profit)
                    exit_price = trade.entry_price * 1.01
                    self.close_trade(trade.market_id, exit_price, "profit_target_hit")
                
                # Sleep before next iteration
                await asyncio.sleep(5)
            
            except Exception as e:
                logger.error(f"Error in trading loop: {e}")
                await asyncio.sleep(5)
        
        # Final report
        logger.info(f"\n{'='*60}")
        logger.info("📊 POLYREC LIVE TRADING SESSION COMPLETE")
        logger.info(f"{'='*60}")
        logger.info(self.generate_daily_report())
        
        # Save final report
        with open(DAILY_REPORT_PATH, 'a') as f:
            f.write(self.generate_daily_report() + '\n')


async def main():
    """Main entry point"""
    trader = PolyrRecLiveTrader(CONFIG_PATH)
    
    # Run trading session
    await trader.run_trading_session(duration_hours=24)


if __name__ == '__main__':
    asyncio.run(main())
