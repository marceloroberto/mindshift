"""SQLite persistence layer for Mindshift."""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from pathlib import Path

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mode TEXT NOT NULL CHECK(mode IN ('criacao', 'varredura', 'reuniao', 'buffer')),
    started_at DATETIME NOT NULL,
    ended_at DATETIME,
    duration_seconds INTEGER,
    checkpoint_note TEXT
);

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    mode TEXT NOT NULL CHECK(mode IN ('inbox', 'criacao', 'varredura', 'reuniao')),
    status TEXT NOT NULL DEFAULT 'todo' CHECK(status IN ('todo', 'done')),
    is_anchor INTEGER DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    completed_at DATETIME
);

CREATE TABLE IF NOT EXISTS daily_anchors (
    date TEXT PRIMARY KEY,
    anchor_task TEXT NOT NULL,
    completed INTEGER DEFAULT 0
);
"""


def default_data_dir() -> Path:
    """Return the XDG data directory for Mindshift (~/.local/share/mindshift)."""
    xdg_data = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg_data) if xdg_data else Path.home() / ".local" / "share"
    return base / "mindshift"


def now_iso() -> str:
    """Local ISO-8601 timestamp with second precision."""
    return datetime.now().replace(microsecond=0).isoformat(sep=" ")


def today_str() -> str:
    return datetime.now().strftime("%Y-%m-%d")


class Database:
    """Thin SQLite wrapper managing state.db connection and schema."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA synchronous = FULL;")
        return conn

    def init_schema(self) -> None:
        conn = self.connect()
        try:
            conn.execute("PRAGMA journal_mode = WAL;")
            with conn:
                conn.executescript(SCHEMA_SQL)
        finally:
            conn.close()
