import os
from dotenv import load_dotenv
from py_clob_client.client import ClobClient
from py_clob_client.constants import POLYGON
from py_clob_client.clob_types import ApiCreds

load_dotenv()

pk = os.getenv("POLY_PRIVATE_KEY")
api_key = os.getenv("POLY_API_KEY")
api_secret = os.getenv("POLY_API_SECRET")
api_pass = os.getenv("POLY_API_PASSPHRASE")
funder = os.getenv("POLY_SAFE_ADDRESS")

print(f"Testing with:")
print(f"  Signer: {pk[:10]}...")
print(f"  Funder: {funder}")
print(f"  API Key: {api_key}")

creds = ApiCreds(api_key=api_key, api_secret=api_secret, api_passphrase=api_pass)
client = ClobClient(host="https://clob.polymarket.com", key=pk, chain_id=POLYGON, creds=creds, funder=funder)

try:
    print("Attempting to get orders...")
    orders = client.get_orders()
    print(f"Success! Found {len(orders)} orders.")
except Exception as e:
    print(f"Failed: {e}")
