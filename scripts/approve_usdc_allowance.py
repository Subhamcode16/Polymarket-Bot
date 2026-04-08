#!/usr/bin/env python3
"""
One-time USDC allowance approval for all three Polymarket CLOB exchange contracts.
Run this ONCE before the bot can place trades.

Fixes vs original:
  - EIP-1559 dynamic gas (fetches live baseFee + 35 gwei tip)
  - No demo/rate-limited Alchemy key — public RPCs only
  - web3.py v5/v6 raw_transaction attribute compatibility
  - Always re-approves to MAX_UINT256 (skips no contract)
"""

import os
import sys
import time
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, '.env'))

try:
    from web3 import Web3
    from eth_account import Account
except ImportError:
    print("❌  web3 not installed.  Run:  pip install web3")
    sys.exit(1)

# ── CONFIG ────────────────────────────────────────────────────────────────────

# Public Polygon RPCs — no API key required, tried in order
RPC_URLS = [
    "https://polygon-rpc.com/",
    "https://rpc.ankr.com/polygon",
    "https://polygon.llamarpc.com",
    "https://polygon-bor-rpc.publicnode.com",
    "https://matic-mainnet.chainstacklabs.com",
    "https://1rpc.io/matic",
    "https://rpc-mainnet.maticvigil.com",
]

PRIVATE_KEY = os.getenv("POLY_PRIVATE_KEY", "").strip()
if not PRIVATE_KEY:
    print("❌  POLY_PRIVATE_KEY not set in .env")
    sys.exit(1)
if not PRIVATE_KEY.startswith("0x"):
    PRIVATE_KEY = "0x" + PRIVATE_KEY

# USDC.e (PoS) on Polygon — what Polymarket uses
USDC_ADDRESS = Web3.to_checksum_address("0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174")

# All 3 Polymarket CLOB contracts that need MAX allowance
EXCHANGE_CONTRACTS = {
    "CTF Exchange":          "0x4bFb41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E",
    "Neg Risk CTF Exchange": "0xC5d563A36AE78145C45a50134d48A1215220f80a",
    "Neg Risk Adapter":      "0xd91E80cF2E7be2e162c6513ceD06f1dD0dA35296",
}

ERC20_ABI = [
    {
        "name": "approve",
        "type": "function",
        "inputs":  [{"name": "spender", "type": "address"}, {"name": "amount", "type": "uint256"}],
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "nonpayable",
    },
    {
        "name": "allowance",
        "type": "function",
        "inputs":  [{"name": "owner", "type": "address"}, {"name": "spender", "type": "address"}],
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
    },
    {
        "name": "balanceOf",
        "type": "function",
        "inputs":  [{"name": "account", "type": "address"}],
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
    },
    {
        "name": "decimals",
        "type": "function",
        "inputs":  [],
        "outputs": [{"name": "", "type": "uint8"}],
        "stateMutability": "view",
    },
]

MAX_UINT256 = 2**256 - 1


# ── HELPERS ───────────────────────────────────────────────────────────────────

def connect_rpc() -> Web3:
    """Try each public RPC until one responds to an actual eth_blockNumber call."""
    for url in RPC_URLS:
        try:
            w3 = Web3(Web3.HTTPProvider(url, request_kwargs={"timeout": 15}))
            # is_connected() is a no-op — verify with a real call
            block = w3.eth.block_number
            print(f"✅  Connected → {url}  (block #{block:,})")
            return w3
        except Exception as ex:
            print(f"⚠️   {url} — {ex}")
    print("❌  All RPCs unreachable. Check your internet connection.")
    sys.exit(1)


def get_eip1559_gas(w3: Web3) -> dict:
    """
    Fetch live EIP-1559 gas params.
    Tries 'latest' (universal), then 'pending'.
    Falls back to legacy gasPrice if neither works.
    """
    for tag in ("latest", "pending"):
        try:
            block    = w3.eth.get_block(tag)
            base_fee = block.get("baseFeePerGas")
            if base_fee is None:
                continue
            tip     = w3.to_wei(35, "gwei")
            max_fee = base_fee * 2 + tip
            print(f"⛽  Gas [{tag}]  baseFee={w3.from_wei(base_fee,'gwei'):.1f} gwei  "
                  f"tip={w3.from_wei(tip,'gwei'):.0f} gwei  "
                  f"maxFee={w3.from_wei(max_fee,'gwei'):.1f} gwei")
            return {"maxFeePerGas": max_fee, "maxPriorityFeePerGas": tip}
        except Exception as ex:
            print(f"⚠️   EIP-1559 block '{tag}' failed: {ex}")

    # Hard fallback — legacy pricing
    gas_price = w3.to_wei(80, "gwei")
    print(f"⚠️   Using legacy gasPrice fallback: {w3.from_wei(gas_price,'gwei'):.0f} gwei")
    return {"gasPrice": gas_price}



def send_raw(w3: Web3, signed_tx) -> bytes:
    """web3.py v5/v6 compatibility: both rawTransaction and raw_transaction."""
    raw = getattr(signed_tx, "raw_transaction", None) \
       or getattr(signed_tx, "rawTransaction", None)
    if raw is None:
        raise AttributeError("Cannot find raw transaction bytes on signed tx object.")
    return w3.eth.send_raw_transaction(raw)


# ── MAIN ──────────────────────────────────────────────────────────────────────

def main():
    w3       = connect_rpc()
    account  = Account.from_key(PRIVATE_KEY)
    wallet   = account.address
    usdc     = w3.eth.contract(address=USDC_ADDRESS, abi=ERC20_ABI)
    decimals = usdc.functions.decimals().call()

    raw_usdc  = usdc.functions.balanceOf(wallet).call()
    usdc_bal  = raw_usdc / 10**decimals
    matic_bal = w3.from_wei(w3.eth.get_balance(wallet), "ether")

    print(f"\n{'═'*55}")
    print(f"  Wallet  : {wallet}")
    print(f"  USDC    : ${usdc_bal:,.2f}")
    print(f"  MATIC   : {matic_bal:.6f}  (need ~0.002 for 3 txns)")
    print(f"{'═'*55}\n")

    if float(matic_bal) < 0.002:
        print("⚠️   Low MATIC balance — approval txs may fail for insufficient gas.")

    chain_id  = w3.eth.chain_id
    nonce     = w3.eth.get_transaction_count(wallet, "pending")
    gas_params = get_eip1559_gas(w3)

    approved_count = 0
    failed_count   = 0

    for name, addr in EXCHANGE_CONTRACTS.items():
        spender = Web3.to_checksum_address(addr)

        # Show current allowance for info only — we always re-approve
        current = usdc.functions.allowance(wallet, spender).call()
        current_human = current / 10**decimals

        print(f"\n{'─'*55}")
        print(f"  Contract : {name}")
        print(f"  Address  : {spender}")
        print(f"  Current allowance : ${current_human:,.2f}" if current < MAX_UINT256
              else f"  Current allowance : ∞ (MAX_UINT256)")
        print(f"  Nonce    : {nonce}")
        print(f"⏳  Approving MAX_UINT256 …")

        try:
            tx = usdc.functions.approve(spender, MAX_UINT256).build_transaction({
                "chainId": chain_id,
                "gas":     120_000,
                "nonce":   nonce,
                "from":    wallet,
                **gas_params,
            })

            signed   = account.sign_transaction(tx)
            tx_hash  = send_raw(w3, signed)
            hash_hex = tx_hash.hex()
            print(f"📤  Tx sent   : {hash_hex}")
            print(f"🔗  PolygonScan: https://polygonscan.com/tx/{hash_hex}")

            receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=90)

            if receipt["status"] == 1:
                print(f"✅  Confirmed! Gas used: {receipt['gasUsed']:,}")
                approved_count += 1
                nonce += 1
            else:
                print(f"❌  Transaction REVERTED. Receipt:\n{receipt}")
                failed_count += 1

        except Exception as e:
            print(f"❌  Error approving {name}: {e}")
            failed_count += 1

        time.sleep(2)   # brief pause between txns

    print(f"\n{'═'*55}")
    print(f"  ✅ Approved : {approved_count} / {len(EXCHANGE_CONTRACTS)}")
    if failed_count:
        print(f"  ❌ Failed   : {failed_count} — check errors above")
    else:
        print("  🎉 All contracts approved! Bot is ready to trade.")
    print(f"{'═'*55}\n")


if __name__ == "__main__":
    main()
