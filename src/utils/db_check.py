import sqlite3
import os

DB_PATH = 'calibration.db'

def check_count():
    if not os.path.exists(DB_PATH):
        print(f"❌ {DB_PATH} not found.")
        return
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM classifications")
        count = cursor.fetchone()[0]
        print(f"📊 Current classification entries: {count}")
        conn.close()
    except Exception as e:
        print(f"❌ Error checking DB: {e}")

if __name__ == "__main__":
    check_count()
