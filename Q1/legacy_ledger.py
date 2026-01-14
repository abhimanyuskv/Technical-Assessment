import sqlite3
import time
from threading import Thread
from flask import Flask, request, jsonify

app = Flask(__name__)

# --- Database Setup (Do not modify this setup logic) ---


def init_db():
    conn = sqlite3.connect('ledger.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (id INTEGER PRIMARY KEY, username TEXT, balance REAL, role TEXT)''')

    users = [
        (1, 'alice', 100.0, 'user'),
        (2, 'bob', 50.0, 'user'),
        (3, 'admin', 9999.0, 'admin'),
        (4, 'charlie', 10.0, 'user')
    ]

    c.executemany(
        "INSERT OR IGNORE INTO users (id, username, balance, role) VALUES (?, ?, ?, ?)", users)
    conn.commit()
    conn.close()


init_db()
# -------------------------------------------------------


@app.route('/search', methods=['GET'])
def search_users():
    """
    Search for a user by username. 
    Usage: GET /search?q=alice
    """
    query = request.args.get('q')

    if not query:
        return jsonify({"error": "Missing query parameter"}), 400

    conn = sqlite3.connect('ledger.db')
    cursor = conn.cursor()

    try:
        # SAFE: Parameterized query prevents SQL injection
        cursor.execute(
            "SELECT id, username, role FROM users WHERE username = ?",
            (query,)
        )
        results = cursor.fetchall()
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()

    data = [{"id": r[0], "username": r[1], "role": r[2]} for r in results]
    return jsonify(data)


def handle_transaction(user_id, amount):
    """
    Runs in a background thread to avoid blocking the API.
    """
    time.sleep(3)  # Simulate slow banking API

    conn = sqlite3.connect('ledger.db')
    try:
        cursor = conn.cursor()
        cursor.execute("BEGIN")

        # SAFE + ATOMIC update
        cursor.execute(
            "UPDATE users SET balance = balance - ? WHERE id = ?",
            (amount, user_id)
        )

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@app.route('/transaction', methods=['POST'])
def process_transaction():
    """
    Deducts money from a user's balance.
    Body: {"user_id": 1, "amount": 25.0}
    """
    data = request.json

    if not data:
        return jsonify({"error": "Invalid input"}), 400

    user_id = data.get('user_id')
    amount = data.get('amount')

    if not user_id or not amount or not isinstance(amount, (int, float)) or amount <= 0:
        return jsonify({"error": "Invalid input"}), 400

    # Run slow work in background thread
    thread = Thread(target=handle_transaction, args=(user_id, amount))
    thread.start()

    return jsonify({"status": "processing", "deducted": amount})


if __name__ == '__main__':
    app.run(debug=True, port=5000)
