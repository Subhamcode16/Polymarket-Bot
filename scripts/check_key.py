"""
Safe private key diagnostic - shows length and derived address WITHOUT printing the key itself.
"""
import os, sys
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

raw_key = (os.getenv("POLY_PRIVATE_KEY") or "").strip()

print("=== PRIVATE KEY DIAGNOSTIC ===")
print(f"Key present     : {'YES' if raw_key else 'NO'}")
print(f"Raw length      : {len(raw_key)} characters")
print(f"Has 0x prefix   : {raw_key.startswith('0x')}")

# Strip 0x if present for hex analysis
hex_part = raw_key[2:] if raw_key.startswith("0x") else raw_key
print(f"Hex part length : {len(hex_part)} characters ({len(hex_part)//2} bytes)")

if len(hex_part) == 40:
    print()
    print("!! PROBLEM DETECTED !!")
    print("!! 40 hex chars = 20 bytes = This looks like a WALLET ADDRESS, not a private key !!")
    print("!! Ethereum addresses are 20 bytes. Private keys must be 32 bytes (64 hex chars). !!")
    print()
    print("ACTION: In Phantom, go to Settings > Security & Privacy > Export Private Key")
    print("        The exported key will be 64 hex characters (no 0x prefix)")
elif len(hex_part) == 64:
    print(f"Length OK       : 64 hex chars = 32 bytes (correct private key length)")
    # Try to derive address
    try:
        key_with_prefix = "0x" + hex_part
        from eth_account import Account
        acct = Account.from_key(key_with_prefix)
        print(f"Derived address : {acct.address}")
        expected = "0xE359E7daeB2D1B039794eB42c56D88A97A1ED9A8"
        if acct.address.lower() == expected.lower():
            print(f"Address MATCH   : YES -- correct key for {expected}")
        else:
            print(f"Address MATCH   : NO -- key derives to {acct.address}")
            print(f"Expected        : {expected}")
            print("This key belongs to a DIFFERENT wallet, not the one with MATIC.")
    except Exception as e:
        print(f"Derivation error: {e}")
else:
    print(f"!! UNEXPECTED LENGTH: {len(hex_part)} hex chars. Expected 64.")
    print(f"!! Check for spaces, newlines, or truncation when copying.")
