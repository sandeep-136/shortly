import os
import sqlite3
from pathlib import Path

DB_PATH = os.environ.get("SHORTLY_DB", str(Path(__file__).resolve().parent.parent / "shortly.db"))


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                url TEXT NOT NULL,
                owner TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS clicks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                link_id INTEGER NOT NULL REFERENCES links(id) ON DELETE CASCADE,
                at TEXT NOT NULL DEFAULT (datetime('now')),
                device TEXT NOT NULL,
                referrer TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_clicks_link ON clicks(link_id, at);
            CREATE INDEX IF NOT EXISTS idx_links_owner ON links(owner);
            """
        )
