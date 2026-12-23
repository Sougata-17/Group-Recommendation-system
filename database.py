"""SQLite storage for saved groups and recommendation history."""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "hitharmony.db"


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_conn():
    """FastAPI dependency: one connection per request."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            users_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS recommendations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
            method TEXT NOT NULL,
            alpha REAL NOT NULL,
            result_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
    """)
    conn.commit()
    conn.close()


def create_group(conn, name, users):
    cur = conn.execute("INSERT INTO groups (name, users_json, created_at) VALUES (?, ?, ?)",
                       (name, json.dumps(users), _now()))
    conn.commit()
    return get_group(conn, cur.lastrowid)


def _group_dict(row):
    return {"id": row["id"], "name": row["name"],
            "users": json.loads(row["users_json"]), "created_at": row["created_at"]}


def get_group(conn, group_id):
    row = conn.execute("SELECT * FROM groups WHERE id = ?", (group_id,)).fetchone()
    return _group_dict(row) if row else None


def list_groups(conn):
    rows = conn.execute("SELECT * FROM groups ORDER BY id DESC").fetchall()
    return [{**_group_dict(r), "size": len(json.loads(r["users_json"]))} for r in rows]


def delete_group(conn, group_id):
    cur = conn.execute("DELETE FROM groups WHERE id = ?", (group_id,))
    conn.commit()
    return cur.rowcount > 0


def save_recommendation(conn, group_id, method, alpha, result):
    conn.execute(
        "INSERT INTO recommendations (group_id, method, alpha, result_json, created_at) "
        "VALUES (?, ?, ?, ?, ?)", (group_id, method, alpha, json.dumps(result), _now()))
    conn.commit()


def get_history(conn, group_id):
    rows = conn.execute("SELECT * FROM recommendations WHERE group_id = ? ORDER BY id DESC",
                        (group_id,)).fetchall()
    return [{"id": r["id"], "method": r["method"], "alpha": r["alpha"],
             "created_at": r["created_at"], "result": json.loads(r["result_json"])} for r in rows]