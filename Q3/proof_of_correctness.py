import requests
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import psycopg2

API_URL = "http://127.0.0.1:8000/buy_ticket"

DB_CONFIG = {
    "dbname": "flashsale",
    "user": "postgres",
    "password": "postgres",
    "host": "localhost",
    "port": 5432
}

success = 0
sold_out = 0
errors = 0
lock = threading.Lock()


def buy():
    global success, sold_out, errors
    try:
        r = requests.post(API_URL, timeout=10)

        with lock:
            if r.status_code == 200:
                success += 1
            elif r.status_code == 410:
                sold_out += 1
            else:
                errors += 1

    except Exception as e:
        print("REQUEST FAILED:", e)
        with lock:
            errors += 1


def get_final_stock():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("SELECT stock FROM inventory WHERE item_id = 'A'")
    stock = cur.fetchone()[0]
    conn.close()
    return stock


if __name__ == "__main__":
    TOTAL_REQUESTS = 1000

    with ThreadPoolExecutor(max_workers=100) as executor:
        futures = [executor.submit(buy) for _ in range(TOTAL_REQUESTS)]
        for _ in as_completed(futures):
            pass

    final_stock = get_final_stock()

    print("=== RESULTS ===")
    print(f"Successful purchases: {success}")
    print(f"Sold out responses:   {sold_out}")
    print(f"Errors:               {errors}")
    print(f"Final stock:          {final_stock}")

    assert success == 100, "Overselling or underselling detected!"
    assert final_stock == 0, "Stock mismatch!"
    print("Exactly 100 items sold, no overselling, no underselling.")
