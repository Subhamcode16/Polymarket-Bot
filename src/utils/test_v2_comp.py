import json
import urllib.request
import xml.etree.ElementTree as ET

def test_gamma():
    print("Testing Gamma API...")
    url = "https://gamma-api.polymarket.com/markets?active=true&limit=3"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'PolyrecBot/2.0'})
        with urllib.request.urlopen(req) as res:
            data = json.loads(res.read().decode())
            print(f"✅ Gamma API Success. Fetched {len(data)} markets.")
            if data:
                print(f"Sample Question: {data[0].get('question', 'N/A')}")
                print(f"Sample Volume: {data[0].get('volume', 'N/A')}")
    except Exception as e:
        print(f"❌ Gamma API Error: {e}")

def test_rss():
    print("\nTesting RSS Feed...")
    feed = "https://news.google.com/rss/search?q=crypto+prediction+markets&hl=en-US&gl=US&ceid=US:en"
    try:
        req = urllib.request.Request(feed, headers={'User-Agent': 'Polyrec-V2/2.0'})
        with urllib.request.urlopen(req) as res:
            tree = ET.fromstring(res.read())
            items = tree.findall('.//item')
            print(f"✅ RSS Success. Found {len(items)} entries.")
            if items:
                print(f"Sample Entry: {items[0].find('title').text}")
    except Exception as e:
        print(f"❌ RSS Error: {e}")

if __name__ == "__main__":
    test_gamma()
    test_rss()
