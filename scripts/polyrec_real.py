#!/usr/bin/env python3
"""
POLYREC REAL POLYMARKET TRADING
Connects to real Polymarket CLOB with L2 authentication
Requires: POLY_PRIVATE_KEY, POLY_SAFE_ADDRESS, POLY_API_KEY, POLY_API_SECRET, POLY_API_PASSPHRASE
"""

import json
import logging
import os
import time
import hmac
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
import urllib.request
import urllib.error

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [POLYREC_REAL] - %(levelname)s - %(message)s'
)
logger = logging.getLogger('PolyrRecReal')

CONFIG_PATH = '/home/node/.openclaw/workspace/projects/polymarket-trading/config.json'
TRADE_LOG_PATH = '/home/node/.openclaw/workspace/projects/polymarket-trading/LIVE_TRADES.jsonl'


@dataclass
class Trade:
    timestamp: str
    market_id: str
    market_name: str
    action: str
    entry_price: float
    entry_quantity: float
    entry_usdc: float
    entry_confidence: float
    exit_price: Optional[float] = None
    exit_timestamp: Optional[str] = None
    status: str = "open"
    pnl: float = 0.0
    pnl_percent: float = 0.0
    
    def to_dict(self):
        return asdict(self)


class PolyrRecReal:
    """Real Polymarket trading with L2 auth"""
    
    def __init__(self, config_path: str):
        with open(config_path) as f:
            self.config = json.load(f)
        
        # Load credentials from environment
        self.private_key = os.getenv('POLY_PRIVATE_KEY')
        self.safe_address = os.getenv('POLY_SAFE_ADDRESS')
        self.api_key = os.getenv('POLY_API_KEY')
        self.api_secret = os.getenv('POLY_API_SECRET')
        self.api_passphrase = os.getenv('POLY_API_PASSPHRASE')
        self.wallet_address = self.config['wallet']['address']
        
        # Validate credentials
        if not all([self.private_key, self.safe_address, self.api_key, self.api_secret, self.api_passphrase]):
            logger.error("❌ Missing credentials! Set environment variables:")
            logger.error("  POLY_PRIVATE_KEY, POLY_SAFE_ADDRESS")
            logger.error("  POLY_API_KEY, POLY_API_SECRET, POLY_API_PASSPHRASE")
            raise ValueError("Missing Polymarket credentials")
        
        self.initial_capital = self.config['capital']['initial_usd']
        self.current_balance = self.initial_capital
        self.trades = []
        self.open_positions = {}
        self.daily_loss = 0.0
        self.session_start = datetime.utcnow()
        
        logger.info(f"🚀 POLYREC REAL POLYMARKET TRADING INITIALIZED")
        logger.info(f"   Wallet: {self.wallet_address}")
        logger.info(f"   Safe Address: {self.safe_address}")
        logger.info(f"   Capital: ${self.initial_capital} USDC")
    
    def build_auth_headers(self, method: str, path: str, body: str = "") -> Dict[str, str]:
        """Build L2 authentication headers for Polymarket CLOB API"""
        timestamp = str(int(time.time()))
        
        # Build signature: method + path + body + timestamp + passphrase
        message = method + path + body + timestamp + self.api_passphrase
        signature = hmac.new(
            self.api_secret.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()
        
        return {
            'POLY_ADDRESS': self.wallet_address,
            'POLY_SIGNATURE': signature,
            'POLY_TIMESTAMP': timestamp,
            'POLY_API_KEY': self.api_key,
            'POLY_PASSPHRASE': self.api_passphrase,
            'Content-Type': 'application/json'
        }
    
    def api_call(self, method: str, endpoint: str, body: Optional[Dict] = None) -> Optional[Dict]:
        """Make authenticated API call to Polymarket CLOB"""
        url = f"https://clob.polymarket.com{endpoint}"
        body_str = json.dumps(body) if body else ""
        
        try:
            req = urllib.request.Request(url, method=method)
            
            # Add authentication headers
            headers = self.build_auth_headers(method, endpoint, body_str)
            for key, value in headers.items():
                req.add_header(key, value)
            
            # Add body if present
            if body_str:
                req.data = body_str.encode()
            
            with urllib.request.urlopen(req, timeout=15) as response:
                return json.loads(response.read().decode())
                
        except urllib.error.HTTPError as e:
            logger.warning(f"API {e.code}: {endpoint} - {e.reason}")
            if e.code == 401:
                logger.error("❌ Authentication failed! Check credentials.")
            return None
        except Exception as e:
            logger.warning(f"API error: {e}")
            return None
    
    def check_balance(self) -> float:
        """Get real wallet balance from Polymarket"""
        logger.info("📊 Checking wallet balance...")
        
        response = self.api_call('GET', f'/clob/users/{self.wallet_address}')
        if response:
            # Polymarket returns balance in smallest unit (Wei/6 decimals for USDC)
            balance_wei = float(response.get('approvalTarget', response.get('balance', 0)))
            balance = balance_wei / 1e6
            logger.info(f"   ✅ Balance: ${balance:.2f} USDC")
            return balance
        
        logger.warning(f"   ⚠️ Could not fetch balance, using local: ${self.current_balance:.2f}")
        return self.current_balance
    
    def fetch_real_markets(self) -> List[Dict]:
        """Fetch REAL markets from Polymarket CLOB API (has real liquidity data)"""
        logger.info("📈 Fetching real Polymarket markets...")
        
        try:
            # Use CLOB API for real markets with actual liquidity data
            # Note: Polymarket API returns markets in reverse order, so we need limit=1000 to find open ones
            url = "https://clob.polymarket.com/markets?active=true&limit=1000"
            req = urllib.request.Request(url)
            req.add_header('User-Agent', 'Polyrec/1.0')
            
            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode())
                markets = data.get('data', []) if isinstance(data, dict) else data
                
                # Filter for active, tradeable markets
                filtered = []
                closed_count = 0
                archived_count = 0
                not_accepting_count = 0
                
                for i, market in enumerate(markets):
                    # Skip closed/archived markets
                    if market.get('closed'):
                        closed_count += 1
                        continue
                    if market.get('archived'):
                        archived_count += 1
                        continue
                    if not market.get('accepting_orders'):
                        not_accepting_count += 1
                        continue
                    
                    question = market.get('question', '')
                    condition_id = market.get('condition_id', '')
                    
                    # Get price from orderbook (fallback to 0.5)
                    bid = float(market.get('best_bid', 0.5)) if market.get('best_bid') else 0.5
                    ask = float(market.get('best_ask', 0.5)) if market.get('best_ask') else 0.5
                    mid = (bid + ask) / 2
                    
                    filtered.append({
                        'id': condition_id,
                        'question': question,
                        'bid': bid,
                        'ask': ask,
                        'mid': mid,
                        'liquidity': float(market.get('min_order_size', 10)),
                        'min_order': float(market.get('minimum_order_size', 15)),
                        'is_preferred': False  # Can be enhanced later
                    })
                    
                    logger.info(f"     ✅ Market {i}: {question[:60]}")
                
                logger.info(f"   📊 Filtered {len(markets)} markets: {closed_count} closed, {archived_count} archived, {not_accepting_count} not accepting")
                logger.info(f"   ✅ Found {len(filtered)} active, tradeable markets")
                return filtered
                
        except Exception as e:
            logger.warning(f"   ⚠️ Could not fetch real markets: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def place_real_order(self, market_id: str, side: str, amount: float, price: float) -> Optional[str]:
        """Place REAL order on Polymarket CLOB"""
        logger.info(f"📝 Placing real order: {side} ${amount} @ ${price:.4f}")
        
        order_body = {
            'market_id': market_id,
            'side': side.lower(),  # 'buy' or 'sell'
            'amount': str(amount),
            'price': str(price),
            'funder': self.safe_address
        }
        
        response = self.api_call('POST', '/create-order', order_body)
        if response and 'order_id' in response:
            order_id = response['order_id']
            logger.info(f"   ✅ Order placed: {order_id}")
            return order_id
        
        logger.error(f"   ❌ Order failed: {response}")
        return None
    
    def get_market_price(self, market_id: str) -> Optional[float]:
        """Get current price for a market (no auth needed)"""
        try:
            url = f"https://clob.polymarket.com/markets/{market_id}"
            req = urllib.request.Request(url)
            req.add_header('User-Agent', 'Polyrec/1.0')
            
            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode())
                # Return mid-price between bid and ask
                bid = float(data.get('best_bid', 0.5))
                ask = float(data.get('best_ask', 0.5))
                return (bid + ask) / 2
        except:
            return None
    
    def run_session(self, duration_hours: float = 24):
        """Run real trading session"""
        logger.info(f"\n{'='*70}")
        logger.info("🚀 POLYREC REAL POLYMARKET TRADING SESSION START")
        logger.info(f"{'='*70}\n")
        
        # Check balance first
        self.current_balance = self.check_balance()
        
        # Fetch real markets (retry up to 5 times, then fall back to monitoring)
        markets = self.fetch_real_markets()
        retry_count = 0
        while not markets and retry_count < 5:
            retry_count += 1
            logger.warning(f"⏳ No markets yet (retry {retry_count}/5). Waiting 60s before retry...")
            time.sleep(60)
            markets = self.fetch_real_markets()
        
        if not markets:
            logger.warning("⚠️ No markets available. Bot will monitor and wait for markets to open.")
            logger.warning("   Will retry every 5 minutes.")
            # Don't exit — keep monitoring
        
        if markets:
            logger.info(f"✅ Ready to trade on {len(markets)} real markets\n")
        
        start = datetime.utcnow()
        end = start + timedelta(hours=duration_hours)
        cycle = 0
        
        while datetime.utcnow() < end:
            cycle += 1
            
            # Risk check
            if self.daily_loss <= self.config['risk_management']['daily_loss_limit_usd']:
                logger.error("🛑 Circuit breaker: Daily loss limit exceeded")
                break
            
            logger.info(f"\n📊 Cycle {cycle} | Balance: ${self.current_balance:.2f}")
            
            # Fetch markets each cycle (they may update)
            current_markets = self.fetch_real_markets()
            
            if not current_markets:
                logger.info("   ⏳ No markets available yet. Will retry next cycle.")
                time.sleep(300)  # Wait 5 minutes before retry
                continue
            
            # Generate signals from real market data
            signals = self._generate_signals(current_markets)
            
            if signals:
                logger.info(f"   📈 Generated {len(signals)} signals")
            else:
                logger.info("   ℹ️ No signals generated this cycle")
            
            # Place orders (would be real orders on Polymarket)
            for signal in signals:
                order_id = self.place_real_order(
                    signal['market_id'],
                    signal['action'].lower(),
                    signal['position_size'],
                    signal['price']
                )
                
                if order_id:
                    # In real scenario, would monitor for fills
                    logger.info(f"   Order {order_id} sent to Polymarket")
            
            time.sleep(60)
        
        logger.info(f"\n{'='*70}")
        logger.info("🚀 POLYREC REAL TRADING SESSION COMPLETE")
        logger.info(f"{'='*70}\n")
    
    def _generate_signals(self, markets: List[Dict]) -> List[Dict]:
        """Generate signals from real market data"""
        signals = []
        
        for market in markets:
            confidence = 0.70
            liquidity_bonus = min(0.10, (market['liquidity'] / 50000) * 0.10)
            confidence = confidence + liquidity_bonus
            confidence = min(0.95, max(0.65, confidence))
            
            if confidence < self.config['polyrec_config']['confidence_threshold_min']:
                continue
            
            action = 'BUY' if market['mid'] < 0.5 else 'SELL'
            position_size = min(5.0, self.current_balance * 0.10)
            
            signals.append({
                'market_id': market['id'],
                'market_name': market['question'],
                'action': action,
                'price': market['mid'],
                'confidence': confidence,
                'position_size': position_size
            })
        
        logger.info(f"🎯 Generated {len(signals)} signals")
        return signals


if __name__ == '__main__':
    try:
        trader = PolyrRecReal(CONFIG_PATH)
        trader.run_session(duration_hours=24)
    except ValueError as e:
        logger.error(f"Setup error: {e}")
        logger.error("\nRun this first to generate API credentials:")
        logger.error("""
from py_clob_client.client import ClobClient
import os

client = ClobClient(
    host="https://clob.polymarket.com",
    chain_id=137,
    key=os.getenv("POLY_PRIVATE_KEY"),
)
creds = client.create_or_derive_api_creds()
print(creds)
# Then set env vars from output
""")
