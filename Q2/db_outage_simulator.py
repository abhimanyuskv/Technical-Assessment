import sqlite3
import time

DB_PATH = "events.db"
LOCK_DURATION = 5  # seconds


def simulate_db_lock():
    print(f"[SIMULATOR] Connecting to database: {DB_PATH}")
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    cursor = conn.cursor()

    print(
        f"[SIMULATOR] Acquiring EXCLUSIVE lock for {LOCK_DURATION} seconds...")
    cursor.execute("BEGIN EXCLUSIVE")

    time.sleep(LOCK_DURATION)

    conn.commit()
    conn.close()
    print("[SIMULATOR] Lock released, database is available again.")


if __name__ == "__main__":
    simulate_db_lock()
