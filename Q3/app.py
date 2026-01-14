from fastapi import FastAPI, HTTPException
import psycopg2
from psycopg2.extras import RealDictCursor
import time

app = FastAPI()

DB_NAME = "flashsale"
DB_USER = "postgres"
DB_PASSWORD = "postgres"
DB_HOST = "localhost"
DB_PORT = 5432


def get_connection(dbname=DB_NAME):
    return psycopg2.connect(
        dbname=dbname,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )


def init_db():
    sys_conn = psycopg2.connect(
        dbname="postgres",
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )
    sys_conn.autocommit = True
    sys_cur = sys_conn.cursor()

    sys_cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
    exists = sys_cur.fetchone()

    if not exists:
        print(f"Creating database {DB_NAME}...")
        sys_cur.execute(f"CREATE DATABASE {DB_NAME}")

    sys_cur.close()
    sys_conn.close()

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS inventory (
        item_id TEXT PRIMARY KEY,
        stock INTEGER NOT NULL CHECK (stock >= 0)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS purchase_records (
        id SERIAL PRIMARY KEY,
        item_id TEXT NOT NULL,
        purchased_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cur.execute("SELECT COUNT(*) FROM inventory WHERE item_id = 'A'")
    if cur.fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO inventory (item_id, stock) VALUES (%s, %s)",
            ("A", 100)
        )

    conn.commit()
    cur.close()
    conn.close()


@app.on_event("startup")
def startup():
    init_db()


@app.post("/buy_ticket")
def buy_ticket():
    MAX_RETRIES = 20

    for attempt in range(MAX_RETRIES):
        conn = None
        try:
            conn = get_connection()
            conn.autocommit = False
            cur = conn.cursor(cursor_factory=RealDictCursor)

            cur.execute(
                "SELECT stock FROM inventory WHERE item_id = %s FOR UPDATE",
                ("A",)
            )
            row = cur.fetchone()

            if row is None:
                conn.rollback()
                raise HTTPException(status_code=410, detail="Sold out")

            stock = row["stock"]

            if stock <= 0:
                conn.rollback()
                raise HTTPException(status_code=410, detail="Sold out")

            cur.execute(
                "UPDATE inventory SET stock = stock - 1 WHERE item_id = %s",
                ("A",)
            )

            cur.execute(
                "INSERT INTO purchase_records (item_id) VALUES (%s)",
                ("A",)
            )

            conn.commit()
            return {"status": "success"}

        except HTTPException:
            raise

        except (
            psycopg2.errors.SerializationFailure,
            psycopg2.errors.DeadlockDetected,
            psycopg2.OperationalError
        ):
            if conn:
                conn.rollback()
            time.sleep(0.02 * (attempt + 1))
            continue

        except Exception:
            if conn:
                conn.rollback()
            raise HTTPException(status_code=410, detail="Sold out")

        finally:
            if conn:
                conn.close()

    raise HTTPException(status_code=410, detail="Sold out")
