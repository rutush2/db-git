import json
import sqlite3
import time
import urllib.request

BASE_URL = "http://127.0.0.1:8000/api"
DB_FILE = "target_database.db"


def setup_test_database():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS users;")
    cursor.execute("DROP TABLE IF EXISTS orders;")
    cursor.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);")
    conn.commit()
    conn.close()


def send_post(endpoint: str, payload: dict) -> dict:
    req = urllib.request.Request(
        f"{BASE_URL}{endpoint}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req) as res:
        return json.loads(res.read().decode("utf-8"))


def send_get(endpoint: str) -> dict:
    req = urllib.request.Request(f"{BASE_URL}{endpoint}", method="GET")
    with urllib.request.urlopen(req) as res:
        return json.loads(res.read().decode("utf-8"))


def verify_rollback_flow():
    print("Step 1: Setting up database with 'users' table...")
    setup_test_database()

    print("Step 2: Creating initial baseline commit (Commit A)...")
    commit_a_res = send_post("/commit", {"message": "Initial baseline with users table"})
    commit_a_id = commit_a_res["commit_id"]
    print(f"-> Commit A created: {commit_a_id}")

    print("\nStep 3: Simulating a schema migration (Adding 'orders' table)...")
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, total REAL);")
    conn.commit()
    conn.close()

    print("Step 4: Creating second commit tracking the change (Commit B)...")
    time.sleep(1)
    commit_b_res = send_post("/commit", {"message": "Added orders table"})
    commit_b_id = commit_b_res["commit_id"]
    print(f"-> Commit B created: {commit_b_id}")

    print("\nStep 5: Verifying tables exist in live database before rollback...")
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
    tables_before = [row[0] for row in cursor.fetchall()]
    conn.close()
    print(f"-> Live tables: {tables_before}")

    print(f"\nStep 6: Sending POST request to /rollback targeting {commit_a_id}...")
    rollback_res = send_post("/rollback", {"commit_id": commit_a_id})
    print(f"-> Server response: {rollback_res}")

    print("\nStep 7: Verifying live database schema after rollback execution...")
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
    tables_after = [row[0] for row in cursor.fetchall()]
    conn.close()
    print(f"-> Live tables now: {tables_after}")

    print("\nStep 8: Verifying VCS history branch pointer update...")
    history_res = send_get("/history")
    current_head = history_res["history"][0]["id"]
    print(f"-> Current VCS History Head Pointer: {current_head}")

    if "orders" not in tables_after and current_head == commit_a_id:
        print("\nSUCCESS: Database rolled back and VCS tracking synchronized perfectly.")
    else:
        print("\nFAILURE: Rollback verification did not match expected states.")


if __name__ == "__main__":
    verify_rollback_flow()