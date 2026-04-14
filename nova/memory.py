from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

DB_PATH = Path("nova_memory.db")


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


@dataclass
class MemoryRecord:
    role: str
    message: str


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts DATETIME DEFAULT CURRENT_TIMESTAMP,
                level TEXT NOT NULL,
                message TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts DATETIME DEFAULT CURRENT_TIMESTAMP,
                role TEXT NOT NULL,
                message TEXT NOT NULL
            )
            """
        )
        conn.commit()


def add_log(level: str, message: str) -> None:
    with get_conn() as conn:
        conn.execute("INSERT INTO logs(level, message) VALUES(?, ?)", (level.upper(), message))
        conn.commit()


def add_memory(role: str, message: str) -> None:
    with get_conn() as conn:
        conn.execute("INSERT INTO memory(role, message) VALUES(?, ?)", (role, message))
        conn.commit()


def recent_logs(limit: int = 100) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT ts, level, message FROM logs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


def recent_memory(limit: int = 20) -> list[MemoryRecord]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT role, message FROM memory ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [MemoryRecord(role=row["role"], message=row["message"]) for row in rows]
