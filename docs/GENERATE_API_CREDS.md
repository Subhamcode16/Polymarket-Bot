# Generate Polymarket L2 API Credentials

The sandbox environment doesn't have py-clob-client installed. You need to generate the credentials on your local machine, then provide them.

---

## Option 1: Using Python Locally (RECOMMENDED)

### Step 1: Install py-clob-client
```bash
pip install py-clob-client
```

### Step 2: Generate Credentials
Run this Python script:

```python
from py_clob_client.client import ClobClient
import json

# Your private key
private_key = '0xec5a34f1baa1957d76e3725f9acb2e31e483404d979540c1d34889ecbcfad15a'

# Create client and derive credentials
client = ClobClient(
    host='https://clob.polymarket.com',
    chain_id=137,
    key=private_key
)

# Generate API credentials (one-time)
creds = client.create_or_derive_api_creds()

# Print credentials
print("Copy these values:")
print("-" * 60)
print(f"POLY_API_KEY={creds['apiKey']}")
print(f"POLY_API_SECRET={creds['secret']}")
print(f"POLY_API_PASSPHRASE={creds['passphrase']}")
print("-" * 60)
```

### Step 3: Run It
```bash
python3 generate_creds.py
```

You'll get output like:
```
POLY_API_KEY=clob-api-key-12345...
POLY_API_SECRET=secret-abc123...
POLY_API_PASSPHRASE=passphrase-xyz789...
```

---

## Option 2: Using Web Interface (FASTEST)

1. Go to: https://polymarket.com/settings
2. Look for "API Credentials" or "Developer Settings"
3. Click "Generate API Key"
4. You'll see:
   - API Key
   - Secret
   - Passphrase

Copy these 3 values.

---

## Option 3: Using cURL (Advanced)

```bash
curl -X POST https://clob.polymarket.com/auth/derive \
  -H "Content-Type: application/json" \
  -d '{
    "private_key": "0xec5a34f1baa1957d76e3725f9acb2e31e483404d979540c1d34889ecbcfad15a"
  }'
```

---

## Once You Have the 3 Values

Provide them to me in this format:

```
POLY_API_KEY=your_api_key_here
POLY_API_SECRET=your_secret_here
POLY_API_PASSPHRASE=your_passphrase_here
```

Then I'll:
1. ✅ Add them to .env
2. ✅ Start the real Polymarket bot
3. ✅ Begin trading with real Polymarket fills

**ETA to live trading: 2 minutes after you provide the 3 values**

---

## Security Notes

⚠️ **These are like passwords. Keep them private.**
- Don't share them publicly
- Don't commit to version control
- Store them in .env (which is .gitignore'd)
- If leaked, regenerate via Polymarket settings

---

## Troubleshooting

**"ModuleNotFoundError: py_clob_client"**
→ Install: `pip install py-clob_client`

**"Invalid credentials"**
→ Check private key is correct: `0xec5a34f1baa1957d76e3725f9acb2e31e483404d979540c1d34889ecbcfad15a`

**"API not responding"**
→ Polymarket API might be down. Try again in 5 minutes.

---

**Ready to go live once you provide the 3 API credentials! 🚀**
