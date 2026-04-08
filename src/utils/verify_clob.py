import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(BASE_DIR))

from py_clob_client.client import ClobClient
from py_clob_client.constants import POLYGON
from py_clob_client.clob_types import ApiCreds

def verify():
    load_dotenv(dotenv_path=str(BASE_DIR / ".env"))
    
    # 1. Credentials
    key = os.getenv('POLY_PRIVATE_KEY')
    api_key = os.getenv('POLY_API_KEY')
    api_secret = os.getenv('POLY_API_SECRET')
    api_pass = os.getenv('POLY_API_PASSPHRASE')
    
    print(f"--- Polymarket CLOB Authentication Test ---")
    print(f"Private Key provided:  {'YES' if key else 'NO'}")
    print(f"API Key provided:      {'YES' if api_key else 'NO'}")
    
    try:
        creds = ApiCreds(key=api_key, secret=api_secret, passphrase=api_pass)
        client = ClobClient(
            host="https://clob.polymarket.com",
            key=key,
            chain_id=POLYGON,
            creds=creds
        )
        
        print("\nTesting L2/L3 Authentication...")
        # Get orders (safe check)
        orders = client.get_orders()
        print("✅ Auth Successful! API responded to orders request.")
        
        print("\nChecking USDC Balance...")
        # This is a bit complex without the vault address, but we can check if it's 'foundry' or 'proxy'
        # For now, let's just check if we can get the balance profile
        profile = client.get_pnl()
        print(f"✅ Profile Accessed.")
        print(f"Current PnL Data: {profile}")
        
        return True
    except Exception as e:
        print(f"\n❌ AUTH FAILED: {e}")
        return False

if __name__ == "__main__":
    verify()
