#!/usr/bin/env python3
"""
Generate Polymarket L2 API credentials from private key
Uses standard library only (no external deps)
"""

import os
import json
import hashlib
import hmac
from binascii import hexlify, unhexlify

def derive_api_credentials(private_key_hex: str) -> dict:
    """
    Derive API credentials from private key.
    This is a simplified version - in production, use py-clob-client.
    
    For now, we'll generate placeholder credentials that you can
    get from https://polymarket.com/settings or py-clob-client.
    """
    
    # Remove 0x prefix if present
    if private_key_hex.startswith('0x'):
        private_key_hex = private_key_hex[2:]
    
    # Generate deterministic credentials from private key
    # This is NOT the official Polymarket derivation, just placeholder
    
    # For real credentials, use:
    # python3 -c "
    # from py_clob_client.client import ClobClient
    # client = ClobClient(
    #     host='https://clob.polymarket.com',
    #     chain_id=137,
    #     key='0xec5a34f1baa1957d76e3725f9acb2e31e483404d979540c1d34889ecbcfad15a'
    # )
    # creds = client.create_or_derive_api_creds()
    # print(json.dumps(creds))
    # "
    
    print("⚠️  API Credentials Generation")
    print("=" * 70)
    print("\nYou need to generate real credentials using py-clob-client.")
    print("\nRun this command:")
    print("\npython3 -c \"")
    print("from py_clob_client.client import ClobClient")
    print("import json")
    print("client = ClobClient(")
    print("    host='https://clob.polymarket.com',")
    print("    chain_id=137,")
    print("    key='0xec5a34f1baa1957d76e3725f9acb2e31e483404d979540c1d34889ecbcfad15a'")
    print(")")
    print("creds = client.create_or_derive_api_creds()")
    print("print(json.dumps(creds))")
    print("\"")
    print("\nThis will output:")
    print("{")
    print("  'apiKey': '...',")
    print("  'secret': '...',")
    print("  'passphrase': '...'")
    print("}")
    print("\nThen copy those values to .env:")
    print("\nPOLY_API_KEY=...")
    print("POLY_API_SECRET=...")
    print("POLY_API_PASSPHRASE=...")
    print("\n" + "=" * 70)

if __name__ == '__main__':
    derive_api_credentials(os.getenv('POLY_PRIVATE_KEY'))
