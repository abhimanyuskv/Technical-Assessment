from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Any
from collections import deque
import threading
import time
import sqlite3
import json

app = FastAPI()

# ========== CONFIG ==========
BATCH_SIZE = 100
FLUSH_INTERVAL = 1.0  # seconds

# ========== IN-MEMORY BUFFER ==========
event_queue = deque()
queue_lock = threading.Lock()

# ========== DATABASE SETUP ==========
conn = sqlite3.connect("events.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    timestamp TEXT,
    metadata TEXT
)
""")
conn.commit()


# ========== DATA MODEL ==========
class Event(BaseModel):
    user_id: int
    timestamp: str
    metadata: Any


# ========== API ENDPOINT ==========
@app.post("/event", status_code=202)
def ingest_event(event: Event):
    try:
        with queue_lock:
            event_queue.append(event.dict())
        return {"status": "accepted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========== BACKGROUND WORKER ==========
def db_worker():
    while True:
        batch = []

        with queue_lock:
            while event_queue and len(batch) < BATCH_SIZE:
                batch.append(event_queue.popleft())

        if not batch:
            time.sleep(FLUSH_INTERVAL)
            continue

        try:
            insert_batch(batch)
            print(f"Inserted batch of {len(batch)} events")
        except sqlite3.OperationalError as e:
            print("DB locked/unavailable, retrying in 5s:", e)
            with queue_lock:
                for item in reversed(batch):
                    event_queue.appendleft(item)
            time.sleep(5)
        except Exception as e:
            print("Unexpected DB error:", e)
            with queue_lock:
                for item in reversed(batch):
                    event_queue.appendleft(item)
            time.sleep(5)


def insert_batch(batch):
    data = [
        (e["user_id"], e["timestamp"], json.dumps(e["metadata"]))
        for e in batch
    ]

    cursor.executemany(
        "INSERT INTO events (user_id, timestamp, metadata) VALUES (?, ?, ?)",
        data
    )
    conn.commit()


# ========== START WORKER THREAD ==========
threading.Thread(target=db_worker, daemon=True).start()
