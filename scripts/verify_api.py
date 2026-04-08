import requests
import json

def test_apis():
    print("Testing Leaderboard API...")
    url = "https://data-api.polymarket.com/v1/leaderboard?timePeriod=all&orderBy=PNL&limit=5"
    try:
        r = requests.get(url, timeout=10)
        print(f"Status: {r.status_code}")
        if r.status_code == 200:
            traders = r.json()
            print(f"Found {len(traders)} traders.")
            addr = traders[0]['proxyAddress']
            print(f"Top Trader Proxy: {addr}")
            
            print("\nTesting Activity API...")
            act_url = f"https://data-api.polymarket.com/activity?user={addr}&limit=5"
            ra = requests.get(act_url, timeout=10)
            print(f"Status: {ra.status_code}")
            if ra.status_code == 200:
                print(f"Recent Activity Count: {len(ra.json())}")
                print("Sample Activity Data Found.")
            else:
                print(f"Activity Error: {ra.text}")
        else:
            print(f"Leaderboard Error: {r.text}")
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_apis()
