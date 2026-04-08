import os
import traceback
from dotenv import load_dotenv

# Production Trading Imports
try:
    from py_clob_client.client import ClobClient
    from py_clob_client.constants import POLYGON
    from py_clob_client.clob_types import ApiCreds
except ImportError:
    print("❌ Libraries missing!")
    exit(1)

def verify():
    load_dotenv()
    
    # 1. Credentials
    key = os.getenv('POLY_PRIVATE_KEY')
    api_key = os.getenv('POLY_API_KEY')
    api_secret = os.getenv('POLY_API_SECRET')
    api_pass = os.getenv('POLY_API_PASSPHRASE')
    
    print(f"--- Polymarket CLOB Authentication Test ---")
    print(f"Private Key provided:  {'YES' if key else 'NO'}")
    print(f"API Key provided:      {'YES' if api_key else 'NO'}")
    
    try:
        creds = ApiCreds(api_key=api_key, api_secret=api_secret, api_passphrase=api_pass)
        
        # Test 1: Positional initialization
        # host, chain_id, key, creds
        client = ClobClient(
            "https://clob.polymarket.com",
            POLYGON,
            key,
            creds
        )
        
        print("\nTesting L2/L3 Authentication...")
        orders = client.get_orders()
        print("✅ Auth Successful! API responded to orders request.")
        return True
    except Exception as e:
        print(f"\n❌ AUTH FAILED: {e}")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    verify()
