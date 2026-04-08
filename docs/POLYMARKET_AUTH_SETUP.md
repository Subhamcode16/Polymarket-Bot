# Polymarket L2 Authentication Setup

## What We Need

To switch `polyrec_live.py` from **simulated data** to **real Polymarket trading**, we need:

### 1. Private Key
```
POLY_PRIVATE_KEY=0x...
```
The private key for wallet: `0xb6ACE961639ac2fe7F10eE2f6a97140b565E0d1f`

### 2. Safe Address (Funder Address)
```
POLY_SAFE_ADDRESS=0x...
```
Found at: https://polymarket.com/settings (shows your account address)

### 3. API Credentials (Auto-Generated from Private Key)
These are derived ONE TIME from your private key:

```python
from py_clob_client.client import ClobClient

client = ClobClient(
    host="https://clob.polymarket.com",
    chain_id=137,
    key="YOUR_PRIVATE_KEY_HERE",
)
creds = client.create_or_derive_api_creds()
print(creds)
# Output:
# {
#   "apiKey": "...",
#   "secret": "...",
#   "passphrase": "..."
# }
```

Then save to `.env`:
```
POLY_API_KEY=...
POLY_API_SECRET=...
POLY_API_PASSPHRASE=...
```

---

## Setup Steps

### Step 1: Provide Private Key & Safe Address
You provide:
- Private key for `0xb6ACE961639ac2fe7F10eE2f6a97140b565E0d1f`
- Safe address from polymarket.com/settings

### Step 2: Generate API Credentials
I'll run the derival script and save credentials

### Step 3: Update Config
Update `polyrec_live.py` to use real Polymarket API

### Step 4: Switch Live Bot
Kill current simulated bot, start real bot

---

## What Happens After Setup

✅ **Real Polymarket Data**
- Fetch real markets from Polymarket
- Fetch real order book prices
- Get real liquidity & volume data

✅ **Real Order Execution**
- Place real orders on Polymarket
- Get real fills from CLOB
- Trade with real P&L

✅ **Real Balance Updates**
- Query wallet USDC balance
- Track real position sizes
- Execute with real capital

---

## Security Notes

⚠️ **Private Key Safety**
- Never commit private key to repo
- Store in `.env` (gitignored)
- Never share or log

⚠️ **API Credentials**
- Auto-generated from private key
- Never regenerate unless absolutely necessary
- Store in `.env` only

⚠️ **Capital at Risk**
- Once live, $20 USDC will be at real risk
- Order execution is real
- Losses are real

---

## Estimated Time to Live

1. Receive private key + safe address: 5 mins
2. Generate API credentials: 2 mins
3. Update bot config: 5 mins
4. Switch to real bot: 1 min

**Total: ~13 minutes to real Polymarket trading**

---

## Ready?

Provide:
```
POLY_PRIVATE_KEY=0x...
POLY_SAFE_ADDRESS=0x...
```

And we'll go live on real Polymarket immediately.
