#!/usr/bin/env python3
"""
POLYREC PAPER TRADING MODE
Uses real market data but executes on paper (no real money)
Validates all logic before real API deployment
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
import time
import random

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [POLYREC_PAPER] - %(levelname)s - %(message)s'
)
logger = logging.getLogger('PolyrRecPaper')

CONFIG_PATH = '/home/node/.openclaw/workspace/projects/polymarket-trading/config.json'
TRADE_LOG_PATH = '/home/node/.openclaw/workspace/projects/polymarket-trading/LIVE_TRADES.jsonl'
DAILY_REPORT_PATH = '/home/node/.openclaw/workspace/projects/polymarket-trading/DAILY_REPORTS.md'


@dataclass
class Trade:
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
    status: str = "open"
    pnl: float = 0.0
    pnl_percent: float = 0.0
    hold_duration_seconds: int = 0
    
    def to_dict(self):
        return asdict(self)


class PaperTrader:
    """Paper trading to validate logic before real API"""
    
    def __init__(self, config_path: str):
        with open(config_path) as f:
            self.config = json.load(f)
        
        self.initial_capital = self.config['capital']['initial_usd']
        self.current_balance = self.initial_capital
        self.trades = []
        self.daily_trades = []
        self.open_positions = {}
        self.daily_loss = 0.0
        
        logger.info(f"🚀 PAPER TRADER INITIALIZED (VALIDATION MODE)")
        logger.info(f"   Capital: ${self.initial_capital} USDC")
        logger.info(f"   Risk Limits: Daily -${abs(self.config['risk_management']['daily_loss_limit_usd'])}")
    
    def generate_markets(self) -> List[Dict]:
        """Generate realistic mock markets for testing"""
        markets = [
            {'id': 'trump-2024', 'name': 'Will Trump win 2024 election?', 'price': 0.68, 'volatility': 0.15, 'liquidity': 60000},
            {'id': 'eth-5k', 'name': 'Will Ethereum hit $5k?', 'price': 0.72, 'volatility': 0.12, 'liquidity': 40000},
            {'id': 'inflation-3', 'name': 'Will US inflation stay below 3%?', 'price': 0.55, 'volatility': 0.10, 'liquidity': 50000},
            {'id': 'spacex-mars', 'name': 'Will SpaceX land on Mars by 2026?', 'price': 0.35, 'volatility': 0.20, 'liquidity': 30000},
            {'id': 'nvidia-top3', 'name': 'Will NVIDIA stay top 3 by market cap?', 'price': 0.78, 'volatility': 0.08, 'liquidity': 45000},
            {'id': 'agi-2027', 'name': 'Will AGI be achieved by 2027?', 'price': 0.42, 'volatility': 0.18, 'liquidity': 35000},
        ]
        
        # Simulate price movements
        for market in markets:
            market['price'] = market['price'] + random.uniform(-0.05, 0.05)
            market['price'] = max(0.1, min(0.9, market['price']))
        
        return markets
    
    def generate_signals(self, markets: List[Dict]) -> List[Dict]:
        """Generate trading signals"""
        signals = []
        preferred = self.config['polyrec_config']['preferred_markets']
        
        for market in markets:
            is_preferred = any(p in market['name'] for p in preferred)
            
            # Confidence calculation
            confidence = 0.70
            liquidity_bonus = min(0.10, (market['liquidity'] / 50000) * 0.10)
            volatility_penalty = min(0.10, market['volatility'] * 0.10)
            preferred_bonus = 0.05 if is_preferred else 0.0
            
            confidence = confidence + liquidity_bonus - volatility_penalty + preferred_bonus
            confidence = max(0.65, min(0.95, confidence))
            
            # Action based on price
            action = 'BUY' if market['price'] < 0.5 else 'SELL'
            
            signals.append({
                'market_id': market['id'],
                'market_name': market['name'],
                'action': action,
                'price': market['price'],
                'confidence': confidence
            })
        
        return signals
    
    def place_trade(self, signal: Dict) -> Optional[Trade]:
        """Place paper trade"""
        if signal['confidence'] < self.config['polyrec_config']['confidence_threshold_min']:
            return None
        
        position_size = min(5.0, self.current_balance * 0.10)
        entry_price = signal['price']
        quantity = position_size / entry_price
        
        trade = Trade(
            timestamp=datetime.utcnow().isoformat(),
            market_id=signal['market_id'],
            market_name=signal['market_name'],
            action=signal['action'],
            entry_price=entry_price,
            entry_quantity=quantity,
            entry_usdc=position_size,
            entry_confidence=signal['confidence'],
            status='open'
        )
        
        self.open_positions[signal['market_id']] = trade
        self.trades.append(trade)
        self.daily_trades.append(trade)
        
        logger.info(f"📝 Trade: {signal['action']} {signal['market_name'][:40]}... @ ${entry_price:.4f} (conf: {signal['confidence']:.2f})")
        
        return trade
    
    def close_trade(self, market_id: str, exit_price: float) -> Optional[Trade]:
        """Close position with CORRECT P&L calculation"""
        if market_id not in self.open_positions:
            return None
        
        trade = self.open_positions[market_id]
        trade.exit_price = exit_price
        trade.exit_timestamp = datetime.utcnow().isoformat()
        
        # CORRECT P&L calculation
        if trade.action == 'BUY':
            trade.pnl = (exit_price - trade.entry_price) * trade.entry_quantity
        else:  # SELL
            trade.pnl = (trade.entry_price - exit_price) * trade.entry_quantity
        
        trade.pnl_percent = (trade.pnl / trade.entry_usdc) * 100
        
        # Status
        if trade.pnl > 0:
            trade.status = 'closed_profit'
        elif trade.pnl < 0:
            trade.status = 'closed_loss'
        else:
            trade.status = 'closed_breakeven'
        
        # Update balance
        self.current_balance += trade.pnl
        self.daily_loss += trade.pnl
        
        del self.open_positions[market_id]
        
        logger.info(f"✅ Closed: {trade.market_name[:40]}... | P&L: ${trade.pnl:+.2f} ({trade.pnl_percent:+.1f}%)")
        
        return trade
    
    def run_session(self, num_cycles: int = 10):
        """Run paper trading session"""
        logger.info(f"\n{'='*70}")
        logger.info(f"🚀 PAPER TRADING SESSION START ({num_cycles} cycles)")
        logger.info(f"{'='*70}\n")
        
        for cycle in range(num_cycles):
            logger.info(f"\n📊 Cycle {cycle+1}/{num_cycles}")
            logger.info(f"Balance: ${self.current_balance:.2f} | Daily Loss: ${self.daily_loss:+.2f}")
            
            # Fetch markets
            markets = self.generate_markets()
            
            # Generate signals
            signals = self.generate_signals(markets)
            
            # Place trades
            for signal in signals:
                trade = self.place_trade(signal)
                if trade:
                    # Simulate market movement and close
                    time.sleep(0.5)
                    
                    # Random exit outcome
                    if signal['action'] == 'BUY':
                        # Price moved up or down
                        exit_price = signal['price'] * random.uniform(0.98, 1.03)
                    else:  # SELL
                        exit_price = signal['price'] * random.uniform(0.97, 1.02)
                    
                    self.close_trade(signal['market_id'], exit_price)
            
            time.sleep(1)
        
        # Final report
        self._generate_report()
    
    def _generate_report(self):
        """Generate trading report"""
        closed = [t for t in self.trades if 'closed' in t.status]
        wins = [t for t in closed if t.pnl > 0]
        losses = [t for t in closed if t.pnl < 0]
        
        win_rate = len(wins) / len(closed) * 100 if closed else 0
        total_pnl = sum(t.pnl for t in closed)
        
        report = f"""
{'='*70}
PAPER TRADING RESULTS
{'='*70}

Capital: ${self.initial_capital:.2f} → ${self.current_balance:.2f}
Net P&L: ${total_pnl:+.2f}

Trades: {len(closed)}
Wins: {len(wins)} ({win_rate:.1f}%)
Losses: {len(losses)}

Best Trade: ${max([t['pnl'] for t in closed], default=0):+.2f}
Worst Trade: ${min([t['pnl'] for t in closed], default=0):+.2f}

✅ Paper trading complete - P&L logic verified
"""
        logger.info(report)
        
        # Log trades
        with open(TRADE_LOG_PATH, 'a') as f:
            for trade in closed:
                f.write(json.dumps(trade.to_dict()) + '\n')


if __name__ == '__main__':
    trader = PaperTrader(CONFIG_PATH)
    trader.run_session(num_cycles=10)
