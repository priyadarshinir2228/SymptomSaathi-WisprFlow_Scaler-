"""SQLite storage. No audio is ever stored; transcripts are purged after 24 hours."""
from __future__ import annotations

import json
import os
import sqlite3
import time
from contextlib import contextmanager

DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "..", "data", "saathi.db"))
RETENTION_SECONDS = 24 * 3600


@contextmanager
def connect():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init() -> None:
    with connect() as c:
        c.execute(
            """CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                token INTEGER NOT NULL,
                created REAL NOT NULL,
                seen INTEGER NOT NULL DEFAULT 0,
                payload TEXT NOT NULL
            )"""
        )


def purge_old() -> None:
    with connect() as c:
        c.execute("DELETE FROM sessions WHERE created < ?", (time.time() - RETENTION_SECONDS,))


def next_token() -> int:
    start_of_day = time.time() - (time.time() % 86400)
    with connect() as c:
        row = c.execute("SELECT MAX(token) FROM sessions WHERE created >= ?", (start_of_day,)).fetchone()
    return (row[0] or 0) + 1


def save(payload: dict) -> dict:
    token = next_token()
    payload = {**payload, "token": token}
    with connect() as c:
        cur = c.execute(
            "INSERT INTO sessions (token, created, payload) VALUES (?, ?, ?)",
            (token, time.time(), json.dumps(payload, ensure_ascii=False)),
        )
        payload["id"] = cur.lastrowid
    return payload


def queue(include_seen: bool = False) -> list[dict]:
    purge_old()
    with connect() as c:
        rows = c.execute(
            "SELECT id, token, created, seen, payload FROM sessions"
            + ("" if include_seen else " WHERE seen = 0")
        ).fetchall()
    items = []
    for r in rows:
        p = json.loads(r["payload"])
        p.update(id=r["id"], token=r["token"], created=r["created"], seen=bool(r["seen"]))
        items.append(p)
    rank = {"red": 0, "amber": 1, "green": 2}
    items.sort(key=lambda p: (p["seen"], rank.get(p.get("urgency"), 3), p["created"]))
    return items


def get(session_id: int) -> dict | None:
    purge_old()
    with connect() as c:
        r = c.execute("SELECT id, token, created, seen, payload FROM sessions WHERE id = ?", (session_id,)).fetchone()
    if not r:
        return None
    p = json.loads(r["payload"])
    p.update(id=r["id"], token=r["token"], created=r["created"], seen=bool(r["seen"]))
    return p


def mark_seen(session_id: int) -> bool:
    with connect() as c:
        cur = c.execute("UPDATE sessions SET seen = 1 WHERE id = ?", (session_id,))
    return cur.rowcount > 0


def count() -> int:
    with connect() as c:
        return c.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
