from __future__ import annotations

import hashlib
import os
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

DEFAULT_DB = Path(__file__).resolve().parent.parent / "data" / "jarvis.sqlite3"


def _connect() -> sqlite3.Connection:
    path = Path(os.getenv("JARVIS_DB_PATH", str(DEFAULT_DB)))
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


@contextmanager
def _database() -> Iterator[sqlite3.Connection]:
    db = _connect()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def initialize() -> None:
    with _database() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                memory_enabled INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                token_hash TEXT NOT NULL REFERENCES sessions(token_hash) ON DELETE CASCADE,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                token_hash TEXT NOT NULL REFERENCES sessions(token_hash) ON DELETE CASCADE,
                note TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session() -> str:
    initialize()
    token = secrets.token_urlsafe(32)
    with _database() as db:
        db.execute("INSERT INTO sessions(token_hash) VALUES (?)", (_hash(token),))
    return token


def _require_session(db: sqlite3.Connection, token: str) -> str:
    digest = _hash(token)
    if not db.execute("SELECT 1 FROM sessions WHERE token_hash = ?", (digest,)).fetchone():
        raise KeyError("Session not found")
    return digest


def get_session(token: str) -> dict[str, Any]:
    with _database() as db:
        digest = _require_session(db, token)
        session = db.execute(
            "SELECT memory_enabled, created_at FROM sessions WHERE token_hash = ?", (digest,)
        ).fetchone()
        messages = db.execute(
            "SELECT role, content, created_at FROM messages WHERE token_hash = ? ORDER BY id",
            (digest,),
        ).fetchall()
        memories = db.execute(
            "SELECT id, note, created_at FROM memories WHERE token_hash = ? ORDER BY id",
            (digest,),
        ).fetchall()
    return {
        "memory_enabled": bool(session["memory_enabled"]),
        "created_at": session["created_at"],
        "messages": [dict(row) for row in messages],
        "memories": [dict(row) for row in memories],
    }


def set_memory(token: str, enabled: bool) -> None:
    with _database() as db:
        digest = _require_session(db, token)
        db.execute("UPDATE sessions SET memory_enabled = ? WHERE token_hash = ?", (int(enabled), digest))
        if not enabled:
            db.execute("DELETE FROM memories WHERE token_hash = ?", (digest,))


def add_memory(token: str, note: str) -> int:
    with _database() as db:
        digest = _require_session(db, token)
        row = db.execute("SELECT memory_enabled FROM sessions WHERE token_hash = ?", (digest,)).fetchone()
        if not row["memory_enabled"]:
            raise PermissionError("Memory is disabled")
        cursor = db.execute("INSERT INTO memories(token_hash, note) VALUES (?, ?)", (digest, note))
        return int(cursor.lastrowid)


def delete_memory(token: str, memory_id: int) -> None:
    with _database() as db:
        digest = _require_session(db, token)
        db.execute("DELETE FROM memories WHERE token_hash = ? AND id = ?", (digest, memory_id))


def history_for_chat(token: str, limit: int = 20) -> tuple[list[dict[str, str]], list[str]]:
    with _database() as db:
        digest = _require_session(db, token)
        rows = db.execute(
            "SELECT role, content FROM messages WHERE token_hash = ? ORDER BY id DESC LIMIT ?",
            (digest, limit),
        ).fetchall()
        session = db.execute(
            "SELECT memory_enabled FROM sessions WHERE token_hash = ?", (digest,)
        ).fetchone()
        memories = []
        if session["memory_enabled"]:
            memories = [
                row["note"] for row in db.execute(
                    "SELECT note FROM memories WHERE token_hash = ? ORDER BY id DESC LIMIT 20",
                    (digest,),
                ).fetchall()
            ]
    return ([dict(row) for row in reversed(rows)], memories)


def add_message(token: str, role: str, content: str) -> None:
    with _database() as db:
        digest = _require_session(db, token)
        db.execute(
            "INSERT INTO messages(token_hash, role, content) VALUES (?, ?, ?)",
            (digest, role, content),
        )


def clear_history(token: str) -> None:
    with _database() as db:
        digest = _require_session(db, token)
        db.execute("DELETE FROM messages WHERE token_hash = ?", (digest,))


def delete_session(token: str) -> None:
    with _database() as db:
        digest = _require_session(db, token)
        db.execute("DELETE FROM sessions WHERE token_hash = ?", (digest,))
