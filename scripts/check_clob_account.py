"""Check CLOB balance and account info to diagnose the funding issue."""
import os, sys
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=True)

from py_clob_client.client import ClobClient
from py_clob_client.constants import POLYGON
from py_clob_client.clob_types import ApiCreds

pk = os.getenv("POLY_PRIVATE_KEY", "").strip()
if not pk.startswith("0x"):
    pk = "0x" + pk

funder = os.getenv("POLY_SAFE_ADDRESS", "").strip()
sig_type = int(os.getenv("POLY_SIGNATURE_TYPE", "0"))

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

print("=== CLOB ACCOUNT DIAGNOSTICS ===")
print()

# Derive address from key
from eth_account import Account
acct = Account.from_key(pk)
print("EOA address       :", acct.address)

# Get open orders
try:
    orders = client.get_orders()
    print("Open orders       :", len(orders) if isinstance(orders, list) else orders)
except Exception as e:
    print("get_orders error  :", e)

# Get trades/fills
try:
    trades = client.get_trades()
    print("Recent trades     :", len(trades) if isinstance(trades, list) else trades)
except Exception as e:
    print("get_trades error  :", e)

# Get balance from CLOB directly
try:
    bal = client.get_balance()
    print("CLOB balance      :", bal)
except Exception as e:
    print("get_balance error :", e)

# Check what the client resolved funder to
try:
    print("Client funder     :", getattr(client, 'funder', 'N/A'))
    print("Client key attr   :", getattr(client, 'key', 'N/A'))
    print("Client gamer_tag  :", getattr(client, '_signer', 'N/A'))
except Exception as e:
    print("Client attrs error:", e)

# Paginated balance fetch
try:
    import urllib.request, json
    headers = {"User-Agent": "PolyDiag/1.0"}
    # Check positions
    url = f"https://clob.polymarket.com/balance-allowance?asset_type=USDC"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=10) as r:
        print("CLOB balance-allowance:", json.loads(r.read()))
except Exception as e:
    print("balance-allowance error:", e)
