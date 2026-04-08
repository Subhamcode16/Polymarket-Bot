import json
import urllib.request

def check_volumes():
    url = "https://gamma-api.polymarket.com/markets?active=true&limit=100"
    headers = {'User-Agent': 'PolyrecBot/2.0'}
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as res:
            markets = json.loads(res.read().decode())
            print(f"Total markets: {len(markets)}")
            volumes = [float(m.get('volume', 0)) for m in markets]
            if volumes:
                print(f"Min Volume: {min(volumes)}")
                print(f"Max Volume: {max(volumes)}")
                print(f"Avg Volume: {sum(volumes)/len(volumes)}")
                niche = [v for v in volumes if 100000 <= v <= 250000]
                print(f"Markets in $100k-$250k niche: {len(niche)}")
                
                # Check top 10 volumes
                volumes.sort(reverse=True)
                print(f"Top 10 Volumes: {volumes[:10]}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_volumes()
