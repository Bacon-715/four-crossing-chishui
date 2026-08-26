"""Small SQLite-backed JSON state store for application sessions and metadata."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any, Optional

from app.config import get_settings


class AppStateStore:
    """Persist JSON-compatible values by namespace and key."""

    def __init__(self, db_path: Optional[Path] = None):
        settings = get_settings()
        self._db_path = db_path or settings.state_db_path
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(str(self._db_path), timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def _init_db(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS app_state (
                    namespace TEXT NOT NULL,
                    key TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (namespace, key)
                )
                """
            )

    def put(self, namespace: str, key: str, value: Any) -> None:
        payload = json.dumps(value, ensure_ascii=False, default=str)
        now = datetime.now(timezone.utc).isoformat()
        with self._lock, self._connect() as connection:
            connection.execute(
                """
                INSERT INTO app_state(namespace, key, payload, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(namespace, key) DO UPDATE SET
                    payload = excluded.payload,
                    updated_at = excluded.updated_at
                """,
                (namespace, key, payload, now),
            )

    def get(self, namespace: str, key: str) -> Optional[Any]:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT payload FROM app_state WHERE namespace = ? AND key = ?",
                (namespace, key),
            ).fetchone()
        return json.loads(row["payload"]) if row else None

    def list(self, namespace: str) -> list[Any]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                """
                SELECT payload FROM app_state
                WHERE namespace = ?
                ORDER BY updated_at DESC
                """,
                (namespace,),
            ).fetchall()
        return [json.loads(row["payload"]) for row in rows]

    def delete(self, namespace: str, key: str) -> bool:
        with self._lock, self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM app_state WHERE namespace = ? AND key = ?",
                (namespace, key),
            )
        return cursor.rowcount > 0

    def clear(self, namespace: str) -> int:
        with self._lock, self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM app_state WHERE namespace = ?",
                (namespace,),
            )
        return cursor.rowcount


_state_store: Optional[AppStateStore] = None


def get_state_store() -> AppStateStore:
    global _state_store
    if _state_store is None:
        _state_store = AppStateStore()
    return _state_store
