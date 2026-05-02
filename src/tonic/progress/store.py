import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from gi.repository import GLib


SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
  id INTEGER PRIMARY KEY,
  started_at TEXT NOT NULL,
  ended_at TEXT,
  level INTEGER NOT NULL,
  key TEXT NOT NULL,
  duration_seconds INTEGER
);

CREATE TABLE IF NOT EXISTS attempts (
  id INTEGER PRIMARY KEY,
  session_id INTEGER NOT NULL REFERENCES sessions(id),
  scale_degree INTEGER NOT NULL,
  user_answer INTEGER NOT NULL,
  correct INTEGER NOT NULL,
  attempts_count INTEGER NOT NULL,
  timestamp TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _default_db_path() -> Path:
    base = Path(GLib.get_user_data_dir()) / "tonic"
    base.mkdir(parents=True, exist_ok=True)
    return base / "progress.db"


class Store:
    def __init__(self, path: Path | str | None = None):
        self.path = Path(path) if path is not None else _default_db_path()
        self.conn = sqlite3.connect(str(self.path), isolation_level=None)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)

    def start_session(self, level: int, key: str) -> int:
        cur = self.conn.execute(
            "INSERT INTO sessions (started_at, level, key) VALUES (?, ?, ?)",
            (_now(), level, key),
        )
        return cur.lastrowid

    def end_session(self, session_id: int) -> None:
        ended = _now()
        self.conn.execute(
            """
            UPDATE sessions
               SET ended_at = ?,
                   duration_seconds = CAST(
                       (julianday(?) - julianday(started_at)) * 86400 AS INTEGER
                   )
             WHERE id = ?
            """,
            (ended, ended, session_id),
        )

    def record_attempt(
        self,
        session_id: int,
        scale_degree: int,
        user_answer: int,
        correct: bool,
        attempts_count: int,
    ) -> None:
        self.conn.execute(
            """
            INSERT INTO attempts
                (session_id, scale_degree, user_answer, correct, attempts_count, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (session_id, scale_degree, user_answer, int(correct), attempts_count, _now()),
        )

    def close(self) -> None:
        self.conn.close()
