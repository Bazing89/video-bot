"""Small, dependency-free SQLite store used by the Phase 1 controller."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Iterator


SCHEMA = """
CREATE TABLE IF NOT EXISTS app_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS devices (
    serial TEXT PRIMARY KEY,
    model TEXT,
    connection_state TEXT NOT NULL DEFAULT 'disconnected',
    auth_status TEXT NOT NULL DEFAULT 'unknown',
    last_seen_at TEXT
);
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    dry_run INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def connect(path: str | Path = "data/video_bot.db") -> sqlite3.Connection:
    """Open a configured SQLite connection and create its parent directory."""
    database = Path(path).expanduser()
    if str(database) != ":memory:":
        database.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(database))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def get_connection(path: str | Path = "data/video_bot.db") -> sqlite3.Connection:
    """Backward-compatible alias for :func:`connect`."""
    return connect(path)


def initialize_database(connection: sqlite3.Connection) -> None:
    """Create the local Phase 1 tables and default controller state."""
    connection.executescript(SCHEMA)
    connection.execute(
        "INSERT OR IGNORE INTO app_state(key, value) VALUES ('processing', 'running')"
    )
    connection.commit()


@contextmanager
def database(path: str | Path = "data/video_bot.db") -> Iterator[sqlite3.Connection]:
    """Yield an initialized connection and close it when the block exits."""
    connection = connect(path)
    try:
        initialize_database(connection)
        yield connection
    finally:
        connection.close()


class SQLiteDatabase:
    """Convenience operations needed by the CLI controller."""

    def __init__(self, path: str | Path = "data/video_bot.db") -> None:
        self.path = Path(path)

    @contextmanager
    def session(self) -> Iterator[sqlite3.Connection]:
        with database(self.path) as connection:
            yield connection

    def get_state(self, key: str, default: str | None = None) -> str | None:
        with self.session() as connection:
            row = connection.execute("SELECT value FROM app_state WHERE key = ?", (key,)).fetchone()
            return row["value"] if row else default

    def set_state(self, key: str, value: str) -> None:
        with self.session() as connection:
            connection.execute(
                "INSERT INTO app_state(key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )
            connection.commit()

    def list_devices(self) -> list[dict[str, object]]:
        with self.session() as connection:
            rows = connection.execute("SELECT * FROM devices ORDER BY serial").fetchall()
            return [dict(row) for row in rows]

    def create_job(self, url: str, *, dry_run: bool = True) -> int:
        with self.session() as connection:
            cursor = connection.execute(
                "INSERT INTO jobs(url, status, dry_run) VALUES (?, 'pending', ?)",
                (url, int(dry_run)),
            )
            connection.commit()
            return int(cursor.lastrowid or 0)

    def stop_running_jobs(self) -> int:
        with self.session() as connection:
            cursor = connection.execute(
                "UPDATE jobs SET status = 'stopped' WHERE status IN ('pending', 'running')"
            )
            connection.commit()
            return cursor.rowcount


init_db = initialize_database

__all__ = ["SQLiteDatabase", "SCHEMA", "connect", "database", "get_connection", "init_db", "initialize_database"]
