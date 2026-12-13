import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional


class StateStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.session_started_at_ms = int(time.time() * 1000)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS tickets (
                    channel_id TEXT PRIMARY KEY,
                    created_at_ms INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    action_id TEXT,
                    updated_at_ms INTEGER NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS actions (
                    action_id TEXT PRIMARY KEY,
                    channel_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at_ms INTEGER NOT NULL,
                    updated_at_ms INTEGER NOT NULL
                )
                """
            )

    @contextmanager
    def _connect(self) -> Generator[sqlite3.Connection, None, None]:
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def ticket_status(self, channel_id: str) -> Optional[str]:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT status FROM tickets WHERE channel_id = ?", (channel_id,)
            ).fetchone()
            return row["status"] if row else None

    def reserve_ticket(self, channel_id: str, created_at_ms: int, action_id: str) -> bool:
        now = int(time.time() * 1000)
        with self._lock, self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            exists = connection.execute(
                "SELECT 1 FROM tickets WHERE channel_id = ?", (channel_id,)
            ).fetchone()
            if exists:
                return False
            connection.execute(
                "INSERT INTO tickets VALUES (?, ?, 'pending', ?, ?)",
                (channel_id, created_at_ms, action_id, now),
            )
            connection.execute(
                "INSERT INTO actions VALUES (?, ?, 'pending', ?, ?)",
                (action_id, channel_id, now, now),
            )
            return True

    def acknowledge_action(self, action_id: str, success: bool) -> bool:
        now = int(time.time() * 1000)
        status = "sent" if success else "failed"
        with self._lock, self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            action = connection.execute(
                "SELECT channel_id, status FROM actions WHERE action_id = ?",
                (action_id,),
            ).fetchone()
            if action is None or action["status"] != "pending":
                return False
            connection.execute(
                "UPDATE actions SET status = ?, updated_at_ms = ? WHERE action_id = ?",
                (status, now, action_id),
            )
            connection.execute(
                "UPDATE tickets SET status = ?, updated_at_ms = ? WHERE channel_id = ?",
                (status, now, action["channel_id"]),
            )
            return True
