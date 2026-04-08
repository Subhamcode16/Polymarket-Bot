import os
import json
import urllib.request
import urllib.error
from dotenv import load_dotenv

# Load settings
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(BASE_DIR, '.env'))

with open(os.path.join(BASE_DIR, 'config.json')) as f:
    config = json.load(f)

RPC_URL = config['wallet']['rpc_url'] or "https://polygon-rpc.com/"
WALLET_ADDR = config['wallet']['address']
# USDC (PoS) on Polygon contract address
USDC_CONTRACT = "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"

def get_usdc_balance(wallet_addr):
    """
    Calls Polygon RPC to get the USDC balance using eth_call.
    The 'balanceOf(address)' function selector is 0x70a08231.
    """
    # 0x70a08231 + wallet_addr padded to 64 chars
    data = "0x70a08231" + wallet_addr[2:].lower().zfill(64)
    
    payload = {
        "jsonrpc": "2.0",
        "method": "eth_call",
        "params": [
            {"to": USDC_CONTRACT, "data": data},
            "latest"
        ],
        "id": 1
    }
    
    try:
        req = urllib.request.Request(
            RPC_URL, 
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode())
            if 'result' in result:
                # USDC has 6 decimals on Polygon
                raw_balance = int(result['result'], 16)
                return raw_balance / 1_000_000
            else:
                print(f"Error from RPC: {result}")
                return None
    except Exception as e:
        print(f"Failed to connect to RPC: {e}")
        return None

def check_polymarket_health():
    """Checks the health of the Polymarket CLOB API"""
    try:
        with urllib.request.urlopen("https://clob.polymarket.com/health", timeout=5) as res:
            return res.getcode() == 200
    except:
        return False

if __name__ == "__main__":
    print("-" * 50)
    print("POLYREC CONNECTION & BALANCE VERIFICATION")
    print("-" * 50)
    
    print(f"Wallet      : {WALLET_ADDR}")
    print(f"Config Bal : ${config['capital']['initial_usd']:.2f}")
    
    print("\n[1/3] Checking Polygon RPC Connectivity...")
    balance = get_usdc_balance(WALLET_ADDR)
    if balance is not None:
        print(f"✅ RPC Connected. Real Wallet Balance: ${balance:.2f} USDC")
        if abs(balance - config['capital']['initial_usd']) < 0.05:
            print("🟢 SUCCESS: Configuration matches real-world balance.")
        else:
            print(f"⚠️  MISMATCH: Config shows ${config['capital']['initial_usd']:.2f} but wallet has ${balance:.2f}.")
    else:
        print("❌ RPC connection failed. Check your config.json RPC URL.")

    print("\n[2/3] Checking Polymarket API Health...")
    if check_polymarket_health():
        print("✅ Polymarket CLOB API is ONLINE.")
    else:
        print("❌ Polymarket CLOB API appears to be OFFLINE or unreachable.")

    print("\n[3/3] Checking Credentials...")
    keys_missing = []
    for key in ['POLY_API_KEY', 'POLY_API_SECRET', 'POLY_API_PASSPHRASE', 'ANTHROPIC_API_KEY']:
        val = os.getenv(key)
        if not val or "your_" in val:
            keys_missing.append(key)
    
    if not keys_missing:
        print("✅ All required API keys are configured in .env.")
    else:
        print(f"⚠️  Missing or default keys found in .env: {', '.join(keys_missing)}")
        print("   Please populate your .env file with real credentials to trade.")

    print("-" * 50)
