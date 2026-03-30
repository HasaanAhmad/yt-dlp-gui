"""SQLite history for downloads."""

from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class Status(str, Enum):
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


@dataclass
class HistoryRow:
    id: int
    url: str
    title: str | None
    output_dir: str | None
    filepath: str | None
    status: str
    error: str | None
    created_at: float
    updated_at: float


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    _migrate(conn)
    return conn


def _migrate(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS downloads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL,
            title TEXT,
            output_dir TEXT,
            filepath TEXT,
            status TEXT NOT NULL,
            error TEXT,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL
        )
        """
    )
    conn.commit()


def add_download(conn: sqlite3.Connection, url: str, output_dir: str | None) -> int:
    now = time.time()
    cur = conn.execute(
        "INSERT INTO downloads (url, title, output_dir, filepath, status, error, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?)",
        (url, None, output_dir, None, Status.queued.value, None, now, now),
    )
    conn.commit()
    return int(cur.lastrowid)


def update(
    conn: sqlite3.Connection,
    row_id: int,
    *,
    title: str | None = None,
    filepath: str | None = None,
    status: Status | None = None,
    error: str | None = None,
) -> None:
    parts = ["updated_at = ?"]
    vals: list = [time.time()]
    if title is not None:
        parts.append("title = ?")
        vals.append(title)
    if filepath is not None:
        parts.append("filepath = ?")
        vals.append(filepath)
    if status is not None:
        parts.append("status = ?")
        vals.append(status.value)
    if error is not None:
        parts.append("error = ?")
        vals.append(error)
    vals.append(row_id)
    conn.execute(f"UPDATE downloads SET {', '.join(parts)} WHERE id = ?", vals)
    conn.commit()


def list_recent(conn: sqlite3.Connection, limit: int = 200) -> list[HistoryRow]:
    rows = conn.execute(
        "SELECT id, url, title, output_dir, filepath, status, error, created_at, updated_at FROM downloads ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [
        HistoryRow(
            id=r["id"],
            url=r["url"],
            title=r["title"],
            output_dir=r["output_dir"],
            filepath=r["filepath"],
            status=r["status"],
            error=r["error"],
            created_at=r["created_at"],
            updated_at=r["updated_at"],
        )
        for r in rows
    ]


def delete_all(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM downloads")
    conn.commit()
