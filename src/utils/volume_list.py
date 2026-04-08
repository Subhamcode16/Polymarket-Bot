import json
import urllib.request

def check_volumes():
    url = "https://gamma-api.polymarket.com/markets?active=true&limit=100"
    headers = {'User-Agent': 'PolyrecBot/2.0'}
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as res:
            markets = json.loads(res.read().decode())
            vols = sorted([float(m.get('volume', 0)) for m in markets])
            print("Sorted Volumes:")
            for v in vols:
                print(f"{v:,.2f}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_volumes()
