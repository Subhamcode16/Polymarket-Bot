#!/usr/bin/env python3
"""
POLYREC V2 PRODUCTION - Unified Intelligent Trading Engine
Implemented Innovations:
1. Niche Market Filtering ($100k-$250k volume per Gamma API)
2. Materiality Classification using Claude-3.5-Haiku + RSS Context
3. Calibration-Aware Sizing based on Last N Trades
4. Dry Run Mode for safe verification
5. File logging + BOT_PAUSED.flag safety circuit
"""

import json
import logging
import os
import time

# Production Trading Imports
from py_clob_client.client import ClobClient
from py_clob_client.constants import POLYGON
from py_clob_client.clob_types import ApiCreds, OrderArgs
from eth_account import Account
import hmac
import hashlib
import sqlite3
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
import urllib.request
import urllib.error
from dotenv import load_dotenv

# Production Trading Imports
from py_clob_client.client import ClobClient
from py_clob_client.constants import POLYGON
from py_clob_client.clob_types import ApiCreds, OrderArgs
from eth_account import Account

# ---------------------------------------------------------------------------
# PATHS
# ---------------------------------------------------------------------------
BASE_DIR       = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH    = os.path.join(BASE_DIR, 'config.json')
TRADE_LOG_PATH = os.path.join(BASE_DIR, 'data', 'LIVE_TRADES.jsonl')
CALIBRATION_DB = os.path.join(BASE_DIR, 'data', 'calibration.db')
BOT_LOG_FILE   = os.path.join(BASE_DIR, 'logs', 'polyrec_bot.log')
PAUSE_FLAG     = os.path.join(BASE_DIR, 'BOT_PAUSED.flag')

# ---------------------------------------------------------------------------
# DUAL LOGGING  (console + rotating file so claude_debug_agent can read it)
# ---------------------------------------------------------------------------
def _setup_logging() -> logging.Logger:
    fmt = '%(asctime)s - [POLYREC_V2] - %(levelname)s - %(message)s'
    logger = logging.getLogger('PolyrRecV2Prod')
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        # Console handler
        ch = logging.StreamHandler()
        ch.setFormatter(logging.Formatter(fmt))
        logger.addHandler(ch)

        # File handler (appends; debug agent reads this)
        fh = logging.FileHandler(BOT_LOG_FILE, encoding='utf-8')
        fh.setFormatter(logging.Formatter(fmt))
        logger.addHandler(fh)

    return logger

logger = _setup_logging()

# ---------------------------------------------------------------------------
# AI PROVIDER IMPORT
# ---------------------------------------------------------------------------
import sys
sys.path.append(BASE_DIR)
try:
    from src.utils.ai_provider import AIProvider
    AI_PROVIDER_AVAILABLE = True
except ImportError:
    logger.error("❌ src/utils/ai_provider.py not found. AI features disabled.")
    AI_PROVIDER_AVAILABLE = False

# ===========================================================================
# UTILITIES
# ===========================================================================

class RSSContextFetcher:
    """Fetches and parses RSS feeds for market context"""

    @staticmethod
    def fetch_rss_context(feeds: List[str], limit_entries: int = 10) -> str:
        context = []
        for feed_url in feeds:
            try:
                req = urllib.request.Request(
                    feed_url, headers={'User-Agent': 'PolyrecBot/2.0'})
                with urllib.request.urlopen(req, timeout=10) as response:
                    tree = ET.fromstring(response.read())
                    for item in tree.findall('.//item')[:limit_entries]:
                        title    = item.find('title').text or ''
                        pub_date = (item.find('pubDate').text or '').strip()
                        context.append(f"[{pub_date}] {title}")
            except Exception as exc:
                logger.warning(f"RSS fetch failed ({feed_url}): {exc}")

        return "\n".join(context) if context else "No recent news context available."


class CalibrationTracker:
    """Tracks classification accuracy using 'Last N' resolved trades"""

    def __init__(self, db_path: str, n_window: int = 10):
        self.db_path  = db_path
        self.n_window = n_window
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS classifications (
                    trade_id           TEXT PRIMARY KEY,
                    timestamp          REAL,
                    market_id          TEXT,
                    market_question    TEXT,
                    predicted_direction TEXT,
                    materiality_score  REAL,
                    market_resolved    BOOLEAN DEFAULT 0,
                    actual_resolution  TEXT,
                    correct            BOOLEAN,
                    resolved_at        REAL
                )
            ''')
            conn.commit()

    def record_classification(self, trade_id: str, market_id: str,
                              question: str, direction: str, materiality: float):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT OR IGNORE INTO classifications
                (trade_id, timestamp, market_id, market_question,
                 predicted_direction, materiality_score)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (trade_id, time.time(), market_id, question, direction, materiality))
            conn.commit()

    def get_recent_accuracy(self) -> float:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute('''
                SELECT correct FROM classifications
                WHERE market_resolved = 1
                ORDER BY resolved_at DESC
                LIMIT ?
            ''', (self.n_window,)).fetchall()

        if not rows:
            return 0.70   # Optimistic prior when no history yet
        results = [r[0] for r in rows]
        return sum(results) / len(results)

    def get_summary(self) -> Dict:
        with sqlite3.connect(self.db_path) as conn:
            total    = conn.execute("SELECT COUNT(*) FROM classifications").fetchone()[0]
            resolved = conn.execute(
                "SELECT COUNT(*) FROM classifications WHERE market_resolved=1").fetchone()[0]
            correct  = conn.execute(
                "SELECT COUNT(*) FROM classifications WHERE market_resolved=1 AND correct=1").fetchone()[0]
        accuracy = (correct / resolved) if resolved else None
        return {"total": total, "resolved": resolved, "correct": correct, "accuracy": accuracy}


# ===========================================================================
# CORE INTELLIGENCE
# ===========================================================================

class MaterialityClassifier:
    """Classifies market impact using Claude or heuristic fallback"""

    BULLISH = ['win', 'yes', 'rise', 'success', 'gain', 'pass', 'approve', 'launch', 'beat']
    BEARISH = ['lose', 'no', 'fail', 'drop', 'decline', 'reject', 'crash', 'fall', 'miss']

    def __init__(self):
        self.ai = None
        if AI_PROVIDER_AVAILABLE:
            self.ai = AIProvider()
            logger.info(f"✅ {self.ai.provider.upper()} materiality classifier ready.")

    def _heuristic(self, question: str, news: str) -> Dict:
        text    = (question + " " + news).lower()
        b_score = sum(1 for w in self.BULLISH if w in text)
        s_score = sum(1 for w in self.BEARISH  if w in text)
        if b_score > s_score:
            return {"direction": "yes",     "materiality": 0.70, "reasoning": "Heuristic: bullish keywords"}
        elif s_score > b_score:
            return {"direction": "no",      "materiality": 0.70, "reasoning": "Heuristic: bearish keywords"}
        return     {"direction": "neutral", "materiality": 0.40, "reasoning": "Heuristic: neutral"}

    def classify(self, question: str, news_context: str) -> Dict:
        if not self.ai or not self.ai.client:
            return self._heuristic(question, news_context)

        prompt = (
            "You are a prediction market analyst.\n"
            f"Market: {question}\n"
            f"Recent News:\n{news_context}\n\n"
            "Analyze if this news makes the YES outcome more likely or less likely.\n"
            'Respond ONLY in valid JSON: '
            '{"direction": "yes"|"no"|"neutral", "materiality": 0.0-1.0, "reasoning": "..."}'
        )
        try:
            resp_text = self.ai.chat(prompt, system_prompt="You are a JSON-only prediction market analyst.")
            # Clean up potential markdown formatting from AI response
            if "```json" in resp_text:
                resp_text = resp_text.split("```json")[1].split("```")[0].strip()
            
            result = json.loads(resp_text)
            result["materiality"] = max(0.0, min(1.0, float(result.get("materiality", 0))))
            if result.get("direction") not in ("yes", "no", "neutral"):
                result["direction"] = "neutral"
            return result
        except Exception as exc:
            logger.error(f"Claude classification error: {exc}")
            return self._heuristic(question, news_context)


# ===========================================================================
# TRADING ENGINE
# ===========================================================================

class PolyrecV2Prod:

    def __init__(self, config_path: str, dry_run: bool = True):
        # Explicitly load .env for production robustness
        load_dotenv(override=True)
        
        with open(config_path) as f:
            self.config = json.load(f)

        self.dry_run     = dry_run
        self.pause_flag  = self.config['claude_agent']['pause_flag_file']
        self.wallet      = self.config['wallet']['address']
        
        # Load and clean credentials
        self.api_key     = (os.getenv('POLY_API_KEY') or '').strip()
        self.api_secret  = (os.getenv('POLY_API_SECRET') or '').strip()
        self.api_pass    = (os.getenv('POLY_API_PASSPHRASE') or '').strip()
        self.private_key = (os.getenv('POLY_PRIVATE_KEY') or '').strip()
        self.safe_addr   = (os.getenv('POLY_SAFE_ADDRESS') or '').strip()

        self.rss         = RSSContextFetcher()
        self.classifier  = MaterialityClassifier()
        self.calibrator  = CalibrationTracker(
            CALIBRATION_DB,
            self.config['polyrec_config']['calibration_n_window'])

        # ------------------------------------------------------------------
        # LIVE TRADING CLIENT (CLOB)
        # ------------------------------------------------------------------
        if not self.dry_run:
            try:
                logger.info("🔐 Initializing Polymarket CLOB Client...")
                # Correct initialization with ApiCreds (Matches working smoke test v8)
                creds = ApiCreds(
                    api_key=os.getenv("POLY_API_KEY"),
                    api_secret=os.getenv("POLY_API_SECRET"),
                    api_passphrase=os.getenv("POLY_API_PASSPHRASE")
                )
                
                self.client = ClobClient(
                    host="https://clob.polymarket.com",
                    key=os.getenv("POLY_PRIVATE_KEY"),
                    chain_id=POLYGON,
                    creds=creds,
                    funder=os.getenv("POLY_SAFE_ADDRESS"),
                    signature_type=int(os.getenv("POLY_SIGNATURE_TYPE", "2")),
                )
                logger.info("✅ CLOB Client Ready.")
            except Exception as e:
                logger.error(f"❌ Failed to initialize CLOB Client: {e}")
                logger.warning("⚠️ Falling back to DRY RUN mode for safety.")
                self.dry_run = True

        mode = "DRY RUN 🕊️" if self.dry_run else "LIVE 💸"
        logger.info("=" * 60)
        logger.info(f"🚀  POLYREC V2 PRODUCTION STARTED — {mode}")
        logger.info(f"    Wallet  : {self.wallet}")
        logger.info(f"    Capital : ${self.config['capital']['initial_usd']} USDC")
        logger.info("=" * 60)

    # ------------------------------------------------------------------
    # SAFETY: pause-on-flag
    # ------------------------------------------------------------------
    def _check_pause(self):
        if os.path.exists(self.pause_flag):
            logger.warning(
                f"⏸️  BOT_PAUSED.flag detected. Bot is paused by Claude Debug Agent. "
                f"Delete '{self.pause_flag}' to resume.")
            return True
        return False

    # ------------------------------------------------------------------
    # MARKET DISCOVERY
    # ------------------------------------------------------------------
    def fetch_niche_markets(self) -> List[Dict]:
        logger.info("📈 Fetching CURRENT niche markets via Gamma API...")
        # active=true & closed=false & order=volume (for total volume sort)
        url = (f"{self.config['api']['polymarket']['gamma_api_url']}"
               "/markets?active=true&closed=false&order=volume&ascending=false&limit=100")
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'PolyrecBot/2.0'})
            with urllib.request.urlopen(req, timeout=15) as res:
                markets  = json.loads(res.read().decode())
                filtered = []
                current_year = 2025
                
                for m in markets:
                    # 1. Volume Filters
                    total_vol = float(m.get('volume', 0))
                    daily_vol = float(m.get('volume24hr', 0))
                    
                    # 2. Year Filter (Look for 2025 or later in question)
                    question = m.get('question', '')
                    # Simple heuristic: look for 4-digit years
                    import re
                    years = re.findall(r'\b(20\d{2})\b', question)
                    is_future = True
                    if years:
                        if all(int(y) < current_year for y in years):
                            is_future = False

                    # Apply Filters:
                    # - Expanded niche volume ($10k-$1M total)
                    # - Lower daily activity (>$250)
                    # - Not a past-dated question (2025+)
                    if (10_000 <= total_vol <= 1_000_000 and 
                        daily_vol >= 250 and 
                        is_future):
                        
                        # Safe parse: Gamma sometimes returns clobTokenIds as
                        # a JSON string '["123","456"]' instead of a list
                        raw_ids = m.get('clobTokenIds', [])
                        if isinstance(raw_ids, str):
                            try:
                                raw_ids = json.loads(raw_ids)
                            except Exception:
                                raw_ids = []
                        clob_ids = [str(t).strip() for t in raw_ids]
                        condition_id = m.get('conditionId', '')
                        if len(clob_ids) >= 2 and condition_id:
                            filtered.append({
                                'id':           m.get('id', ''),
                                'question':     question,
                                'volume':       total_vol,
                                'daily_vol':    daily_vol,
                                'yes_token':    clob_ids[0],
                                'no_token':     clob_ids[1],
                                'condition_id': condition_id
                            })
                
                logger.info(f"✅ {len(filtered)} current niche markets found (2026+ | >$1k 24h).")
                return filtered
        except Exception as exc:
            logger.error(f"Gamma API error: {exc}")
            return []

    # ------------------------------------------------------------------
    # MAIN CYCLE
    # ------------------------------------------------------------------
    def run_cycle(self):
        if self._check_pause():
            return

        logger.info(f"\n{'─'*50}")
        logger.info(f"🔄 New cycle at {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")

        # 1. News context
        feeds = self.config['api']['polymarket']['rss_feeds']
        news  = self.rss.fetch_rss_context(feeds)
        logger.info(f"📰 RSS context: {len(news.splitlines())} headlines loaded.")

        # 2. Niche markets
        markets = self.fetch_niche_markets()
        if not markets:
            logger.warning("No niche markets found this cycle. Skipping analysis.")
            return

        # 3. Calibration status
        accuracy   = self.calibrator.get_recent_accuracy()
        multiplier = 1.0 if accuracy >= 0.50 else 0.50
        summary    = self.calibrator.get_summary()
        logger.info(
            f"📊 Calibration — Accuracy (last {self.calibrator.n_window}): "
            f"{accuracy:.1%} | Multiplier: {multiplier}x | "
            f"Total: {summary['total']} / Resolved: {summary['resolved']}")

        # 4. Analyze top 5 markets
        for market in markets[:5]:
            logger.info(f"🔍 [{market['volume']:,.0f}] {market['question']}")
            result = self.classifier.classify(market['question'], news)

            direction   = result.get('direction', 'neutral')
            materiality = result.get('materiality', 0.0)
            reasoning   = result.get('reasoning', '')

            logger.info(f"   → {direction.upper()} | Materiality: {materiality:.2f} | {reasoning}")

            if materiality >= 0.60 and direction != 'neutral':
                max_pos  = self.config['risk_management']['max_position_size_usd']
                pos_size = max_pos * multiplier
                
                # Pick correct token for the direction
                token_to_buy = market['yes_token'] if direction.lower() == 'yes' else market['no_token']

                if self.dry_run:
                    logger.info(f"   🕊️  DRY RUN SIGNAL: {direction.upper()} ${pos_size:.2f} on Token ...{token_to_buy[-8:]}")
                else:
                    logger.info(f"   💸 LIVE SIGNAL: Placing {direction.upper()} ${pos_size:.2f}")
                    self._place_execution(token_to_buy, 'BUY', pos_size, market.get('condition_id', ''))

                # Record for calibration regardless of mode
                trade_id = f"v2_{int(time.time())}_{market['id'][:8]}"
                self.calibrator.record_classification(
                    trade_id, market['id'], market['question'],
                    direction, materiality)
                logger.info(f"   📝 Recorded for calibration: {trade_id}")

        logger.info(f"✅ Cycle complete.\n")

    def _verify_token_on_clob(self, condition_id: str, token_id: str) -> bool:
        """Verify a token_id is live and tradeable on the CLOB before placing an order."""
        try:
            url = f"https://clob.polymarket.com/markets/{condition_id}"
            req = urllib.request.Request(url, headers={'User-Agent': 'PolyrecBot/2.0'})
            with urllib.request.urlopen(req, timeout=10) as res:
                data = json.loads(res.read().decode())
            clob_token_ids = [t.get('token_id', '') for t in data.get('tokens', [])]
            if token_id in clob_token_ids:
                logger.info(f"   ✅ Token verified on CLOB: ...{token_id[-8:]}")
                return True
            else:
                logger.warning(f"   ⚠️ Token NOT found on CLOB. Gamma gave: {token_id[-8:]} | CLOB has: {[t[-8:] for t in clob_token_ids]}")
                return False
        except Exception as e:
            logger.error(f"   ❌ CLOB token verification failed: {e}")
            return False

    def _place_execution(self, token_id: str, side: str, amount: float, condition_id: str = ''):
        """Place real market-like limit order on CLOB, with pre-flight token verification."""
        try:
            # Pre-flight: verify this token is actually live on the CLOB
            if condition_id and not self._verify_token_on_clob(condition_id, token_id):
                logger.error(f"❌ Aborting order — token not verified on CLOB for condition {condition_id}")
                return

            # Round size to 2 decimal places (CLOB requirement)
            size = round(amount, 2)
            logger.info(f"💸 [LIVE] Executing {side.upper()} order: token ...{token_id[-8:]} | Size ${size:.2f}")
            
            # Atomic sign + submit in one call
            resp = self.client.create_and_post_order(
                OrderArgs(
                    price=0.99 if side.upper() == 'BUY' else 0.01,
                    size=size,
                    side=side.upper(),
                    token_id=token_id
                )
            )
            
            if resp.get('success'):
                logger.info(f"✅ 🎉 TRADE SUCCESSFUL! Order ID: {resp.get('orderID')} | Token: ...{token_id[-8:]} | Size: ${size:.2f}")
            else:
                logger.error(f"❌ Trade Failed: {resp}")
                
        except Exception as e:
            logger.error(f"❌ Execution Error: {e}")


# ===========================================================================
# ENTRY POINT
# ===========================================================================

def main():
    bot = PolyrecV2Prod(CONFIG_PATH, dry_run=False)  # ← Set to False for real trading
    logger.info("🤖 Bot running. Claude Debug Agent watches every 6 hours.")

    while True:
        try:
            bot.run_cycle()
            logger.info("💤 Sleeping 1 hour before next cycle...")
            time.sleep(3600)
        except KeyboardInterrupt:
            logger.info("🛑 Interrupted by user. Shutting down.")
            break
        except Exception as exc:
            logger.error(f"❌ Unexpected error in main loop: {exc}", exc_info=True)
            time.sleep(300)  # 5-min cooldown before retry


if __name__ == "__main__":
    main()
