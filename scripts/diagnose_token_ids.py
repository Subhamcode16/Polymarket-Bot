#!/usr/bin/env python3
"""
Diagnostic: Compare Gamma API clobTokenIds vs CLOB API market token IDs.
This confirms whether the token ID mismatch is causing the 'Invalid token id' error.
"""
import json, os, urllib.request
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, '.env'))

GAMMA_URL = "https://gamma-api.polymarket.com/markets?active=true&closed=false&order=volume&ascending=false&limit=5"
CLOB_URL  = "https://clob.polymarket.com/markets"

print("=" * 60)
print("STEP 1: Fetching 5 markets from GAMMA API...")
print("=" * 60)
req = urllib.request.Request(GAMMA_URL, headers={'User-Agent': 'PolyrecBot/2.0'})
with urllib.request.urlopen(req, timeout=15) as res:
    gamma_markets = json.loads(res.read().decode())

for m in gamma_markets[:3]:
    q = m.get('question', 'N/A')
    clob_ids = m.get('clobTokenIds', [])
    condition_id = m.get('conditionId', 'N/A')
    market_id = m.get('id', 'N/A')
    print(f"\nQuestion   : {q[:80]}")
    print(f"Market ID  : {market_id}")
    print(f"Condition  : {condition_id}")
    print(f"clobTokenIds (Gamma): {clob_ids}")

print("\n" + "=" * 60)
print("STEP 2: Fetching the same market from CLOB API...")
print("=" * 60)

# Use the CLOB /markets endpoint to look up a market by condition_id
first_condition = gamma_markets[0].get('conditionId', '')
if first_condition:
    clob_market_url = f"https://clob.polymarket.com/markets/{first_condition}"
    try:
        req2 = urllib.request.Request(clob_market_url, headers={'User-Agent': 'PolyrecBot/2.0'})
        with urllib.request.urlopen(req2, timeout=15) as res2:
            clob_market = json.loads(res2.read().decode())
        
        print(f"\nCLOB Market Response for condition: {first_condition}")
        tokens = clob_market.get('tokens', [])
        for t in tokens:
            print(f"  Token ID (CLOB): {t.get('token_id')}, Outcome: {t.get('outcome')}")
        
        # Compare:
        gamma_ids = gamma_markets[0].get('clobTokenIds', [])
        clob_ids  = [t.get('token_id') for t in tokens]
        print(f"\nGamma clobTokenIds : {gamma_ids}")
        print(f"CLOB  token_ids    : {clob_ids}")
        if set(gamma_ids) == set(clob_ids):
            print("\n✅ MATCH — Token IDs are consistent. The issue may be elsewhere.")
        else:
            print("\n❌ MISMATCH — This is the root cause of 'Invalid token id' errors.")
    except Exception as e:
        print(f"CLOB lookup failed: {e}")
else:
    print("No conditionId found in first Gamma market.")
