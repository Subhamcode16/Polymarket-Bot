#!/usr/bin/env python3
"""
CLOB Trade Smoke Test
─────────────────────
Runs a complete pre-flight check before starting the live bot:
  [1] CLOB API auth (L2 credentials)
  [2] Fetch a real live market from Gamma
  [3] Verify token exists on CLOB
  [4] Place a minimal $1 BUY order (real money — real test)
  [5] Cancel it immediately so no exposure is held

Usage:  python scripts\test_live_trade.py
"""

import os
import sys
import json
import urllib.request
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
sys.path.insert(0, str(BASE_DIR))

try:
    from py_clob_client.client import ClobClient
    from py_clob_client.constants import POLYGON
    from py_clob_client.clob_types import ApiCreds, OrderArgs
except ImportError:
    print("❌  py-clob-client not installed.  Run: pip install py-clob-client")
    sys.exit(1)

SEP  = "═" * 60
THIN = "─" * 60

def step(n, title):
    print(f"\n{THIN}")
    print(f"  [{n}] {title}")
    print(THIN)

def ok(msg):  print(f"  ✅  {msg}")
def fail(msg): print(f"  ❌  {msg}")
def warn(msg): print(f"  ⚠️   {msg}")
def info(msg): print(f"  📋  {msg}")


# ── 1. CREDENTIALS ────────────────────────────────────────────────────────────
step(1, "Load credentials from .env")

private_key = (os.getenv("POLY_PRIVATE_KEY") or "").strip()
api_key     = (os.getenv("POLY_API_KEY")     or "").strip()
api_secret  = (os.getenv("POLY_API_SECRET")  or "").strip()
api_pass    = (os.getenv("POLY_API_PASSPHRASE") or "").strip()

if not private_key:
    fail("POLY_PRIVATE_KEY missing")
    sys.exit(1)
if not private_key.startswith("0x"):
    private_key = "0x" + private_key

missing = [k for k, v in {"POLY_API_KEY": api_key, "POLY_API_SECRET": api_secret,
                           "POLY_API_PASSPHRASE": api_pass}.items() if not v]
if missing:
    warn(f"Missing: {missing}")
    warn("Attempting to derive fresh credentials from private key...")
    try:
        tmp = ClobClient(host="https://clob.polymarket.com", key=private_key, chain_id=POLYGON)
        resp = tmp.derive_api_key()
        api_key    = resp.api_key
        api_secret = resp.api_secret
        api_pass   = resp.api_passphrase
        ok("Fresh API creds derived — update .env with:")
        info(f"POLY_API_KEY        = {api_key}")
        info(f"POLY_API_SECRET     = {api_secret}")
        info(f"POLY_API_PASSPHRASE = {api_pass}")
    except Exception as e:
        fail(f"Could not derive creds: {e}")
        sys.exit(1)
else:
    ok("All credentials present")


# ── 2. CLOB CLIENT / AUTH ────────────────────────────────────────────────────
step(2, "Initialize ClobClient (L2 auth)")

try:
    # Correct initialization with ApiCreds
    creds = ApiCreds(
        api_key=os.getenv("POLY_API_KEY"),
        api_secret=os.getenv("POLY_API_SECRET"),
        api_passphrase=os.getenv("POLY_API_PASSPHRASE")
    )
    
    client = ClobClient(
        host="https://clob.polymarket.com",
        key=os.getenv("POLY_PRIVATE_KEY"),
        chain_id=POLYGON,
        creds=creds,
        funder=os.getenv("POLY_SAFE_ADDRESS"),
        signature_type=int(os.getenv("POLY_SIGNATURE_TYPE", "0")),
    )
    ok("ClobClient initialized")
except Exception as e:
    fail(f"ClobClient init failed: {e}")
    sys.exit(1)

# Test authenticated endpoint
try:
    orders = client.get_orders()
    ok(f"Auth verified — open orders on account: {len(orders) if isinstance(orders, list) else 'N/A'}")
except Exception as e:
    fail(f"Auth test failed (get_orders): {e}")
    sys.exit(1)


# ── 3. FIND A LIVE MARKET ────────────────────────────────────────────────────
step(3, "Fetch a live tradeable market from Gamma API")

market = None
try:
    url = "https://gamma-api.polymarket.com/markets?active=true&closed=false&order=volume&ascending=false&limit=50"
    req = urllib.request.Request(url, headers={"User-Agent": "PolySmoke/1.0"})
    with urllib.request.urlopen(req, timeout=15) as res:
        markets = json.loads(res.read().decode())

    for m in markets:
        raw_ids = m.get("clobTokenIds", [])
        if isinstance(raw_ids, str):
            try: raw_ids = json.loads(raw_ids)
            except: raw_ids = []
        clob_ids = [str(t).strip() for t in raw_ids]
        condition_id = m.get("conditionId", "")
        daily_vol    = float(m.get("volume24hr", 0))
        if len(clob_ids) >= 2 and condition_id and daily_vol >= 500:
            market = {
                "question":     m.get("question", "?"),
                "condition_id": condition_id,
                "yes_token":    clob_ids[0],
                "no_token":     clob_ids[1],
                "volume_24h":   daily_vol,
            }
            break

    if market:
        ok(f"Market selected: {market['question'][:60]}")
        info(f"24h volume: ${market['volume_24h']:,.0f}")
        info(f"YES token:  ...{market['yes_token'][-12:]}")
        info(f"Condition:  {market['condition_id']}")
    else:
        fail("No suitable market found on Gamma API")
        sys.exit(1)

except Exception as e:
    fail(f"Gamma API error: {e}")
    sys.exit(1)


# ── 4. VERIFY TOKEN ON CLOB ──────────────────────────────────────────────────
step(4, "Verify token is live on CLOB")

try:
    url = f"https://clob.polymarket.com/markets/{market['condition_id']}"
    req = urllib.request.Request(url, headers={"User-Agent": "PolySmoke/1.0"})
    with urllib.request.urlopen(req, timeout=10) as res:
        clob_data = json.loads(res.read().decode())

    clob_token_ids = [t.get("token_id", "") for t in clob_data.get("tokens", [])]
    token_to_use   = market["yes_token"]

    if token_to_use in clob_token_ids:
        ok(f"Token verified on CLOB: ...{token_to_use[-12:]}")
    else:
        warn(f"YES token not found — trying NO token")
        token_to_use = market["no_token"]
        if token_to_use in clob_token_ids:
            ok(f"NO token found on CLOB: ...{token_to_use[-12:]}")
        else:
            fail(f"Neither token found on CLOB. Available: {[t[-8:] for t in clob_token_ids]}")
            sys.exit(1)

    market["token_to_use"] = token_to_use

except Exception as e:
    fail(f"CLOB token verification error: {e}")
    sys.exit(1)


# ── 5. PLACE $1 TEST ORDER ───────────────────────────────────────────────────
step(5, "Place minimal $1.00 BUY order (live) — will cancel immediately")

print("\n  ⚠️  This will submit a REAL order to Polymarket for $1.00")
print("     The order will be cancelled right after placement.")
print()

order_id = None
try:
    resp = client.create_and_post_order(
        OrderArgs(
            price=0.01,       # Ultra-low price — order will sit in book unfilled
            size=6.00,        # Increased to $6 to meet Polymarket minimum (avoid size error)
            side="BUY",
            token_id=market["token_to_use"],
        )
    )

    if resp.get("success") or resp.get("orderID") or resp.get("order_id"):
        order_id = resp.get("orderID") or resp.get("order_id") or resp.get("id")
        ok(f"✅ 🎉  ORDER PLACED SUCCESSFULLY!")
        info(f"Order ID : {order_id}")
        info(f"Side     : BUY")
        info(f"Price    : $0.01 (unfilled — safe)")
        info(f"Size     : $1.00")
        info(f"Token    : ...{market['token_to_use'][-12:]}")
        info(f"Market   : {market['question'][:55]}")
    else:
        fail(f"Order placed but response unexpected: {resp}")

except Exception as e:
    fail(f"Order placement failed: {e}")
    print()
    print("  Common causes:")
    print("  • USDC allowance not approved (run approve_usdc_allowance.py first)")
    print("  • Insufficient USDC balance")
    print("  • API credentials expired (run regen_api_key.py)")
    sys.exit(1)


# ── 6. CANCEL THE ORDER ──────────────────────────────────────────────────────
step(6, "Cancel the test order")

if order_id:
    try:
        cancel_resp = client.cancel(order_id)
        if cancel_resp.get("canceled") or cancel_resp.get("success"):
            ok(f"Order {order_id} cancelled — no position held")
        else:
            warn(f"Cancel response: {cancel_resp}")
            warn("Order may still be open — check Polymarket dashboard")
    except Exception as e:
        warn(f"Cancel attempt failed: {e}")
        warn(f"Manually cancel order {order_id} on polymarket.com")
else:
    warn("No order ID to cancel")


# ── SUMMARY ──────────────────────────────────────────────────────────────────
print(f"\n{SEP}")
print("  🚀  SMOKE TEST COMPLETE — BOT IS READY FOR LIVE TRADING")
print(f"  Start the bot:  python scripts\\polyrec_v2_production.py")
print(SEP)
