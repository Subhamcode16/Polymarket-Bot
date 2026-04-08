#!/usr/bin/env python3
"""
Regenerate Polymarket CLOB API credentials from the private key.
This will print fresh API key, secret, and passphrase to replace the ones in .env.
"""
import os, sys
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, '.env'))

from py_clob_client.client import ClobClient
from py_clob_client.constants import POLYGON

private_key = (os.getenv('POLY_PRIVATE_KEY') or '').strip()
funder      = (os.getenv('POLY_SAFE_ADDRESS') or '').strip() or None
if not private_key:
    print("❌ POLY_PRIVATE_KEY not found in .env")
    sys.exit(1)

# Ensure correct format
if not private_key.startswith('0x'):
    private_key = '0x' + private_key

if funder:
    print(f"📋 Using proxy/funder wallet: {funder}")

print("🔑 Deriving fresh API credentials from private key...")
try:
    # Initialize with L1 auth + funder so credentials are registered
    # for the (signer, proxy-wallet) pair — required for proxy wallet accounts
    client = ClobClient(
        host="https://clob.polymarket.com",
        key=private_key,
        chain_id=POLYGON,
        funder=funder,
        signature_type=int(os.getenv("POLY_SIGNATURE_TYPE", "0")),
    )

    # Derive + create fresh API credentials (L1 auth required)
    resp = client.derive_api_key()
    print("\n✅ SUCCESS — Fresh credentials generated:")
    print(f"   POLY_API_KEY        = {resp.api_key}")
    print(f"   POLY_API_SECRET     = {resp.api_secret}")
    print(f"   POLY_API_PASSPHRASE = {resp.api_passphrase}")

    # Update .env file automatically
    env_path = os.path.join(BASE_DIR, '.env')
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            lines = f.readlines()
        
        new_lines = []
        updated = set()
        for line in lines:
            if line.startswith('POLY_API_KEY='):
                new_lines.append(f"POLY_API_KEY={resp.api_key}\n")
                updated.add('key')
            elif line.startswith('POLY_API_SECRET='):
                new_lines.append(f"POLY_API_SECRET={resp.api_secret}\n")
                updated.add('secret')
            elif line.startswith('POLY_API_PASSPHRASE='):
                new_lines.append(f"POLY_API_PASSPHRASE={resp.api_passphrase}\n")
                updated.add('passphrase')
            else:
                new_lines.append(line)
        
        with open(env_path, 'w') as f:
            f.writelines(new_lines)
        print(f"\n✅ Updated {env_path} successfully.")
    else:
        print(f"\n⚠️  {env_path} not found. Please update manually.")

except Exception as e:
    print(f"❌ Failed to derive API key: {e}")
    print("\n💡 Tip: Make sure POLY_PRIVATE_KEY is your 64-char hex key (no 0x prefix needed in .env)")
