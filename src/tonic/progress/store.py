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

    # ------------------------------------------------------------------
    # Stats queries
    #
    # All accuracy figures use **first-attempt only** scoring (the same
    # rule that drives the on-screen score) — keep this consistent with
    # `practice_view`/`session.py` or the stats page will quietly tell
    # users a different story than they see during a round.
    # ------------------------------------------------------------------

    def overall_stats(self) -> dict:
        """Total rounds, first-attempt accuracy, total practice seconds."""
        cur = self.conn.execute(
            """
            SELECT
                COUNT(*)                                          AS rounds,
                COUNT(*) FILTER (WHERE attempts_count = 1)        AS first,
                SUM(correct) FILTER (WHERE attempts_count = 1)    AS first_correct
              FROM attempts
            """
        )
        row = cur.fetchone() or (0, 0, 0)
        rounds = row[0] or 0
        first  = row[1] or 0
        first_correct = row[2] or 0
        accuracy = (first_correct / first * 100.0) if first else 0.0

        dur = self.conn.execute(
            "SELECT COALESCE(SUM(duration_seconds), 0) FROM sessions"
        ).fetchone()
        seconds = (dur[0] if dur else 0) or 0
        return {
            "rounds":      rounds,
            "accuracy":    accuracy,
            "seconds":     seconds,
            "sessions":    self.conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0],
        }

    def by_degree(self) -> list[dict]:
        """First-attempt accuracy per scale degree (1..7)."""
        cur = self.conn.execute(
            """
            SELECT scale_degree,
                   COUNT(*) FILTER (WHERE attempts_count = 1)     AS first,
                   SUM(correct) FILTER (WHERE attempts_count = 1) AS first_correct
              FROM attempts
             GROUP BY scale_degree
             ORDER BY scale_degree
            """
        )
        out = []
        for degree, first, first_correct in cur.fetchall():
            first = first or 0
            first_correct = first_correct or 0
            out.append({
                "degree":   degree,
                "first":    first,
                "correct":  first_correct,
                "accuracy": (first_correct / first * 100.0) if first else 0.0,
            })
        return out

    def by_level(self) -> list[dict]:
        """Rounds and first-attempt accuracy per level."""
        cur = self.conn.execute(
            """
            SELECT s.level                                         AS level,
                   COUNT(a.id)                                     AS rounds,
                   COUNT(*) FILTER (WHERE a.attempts_count = 1)    AS first,
                   SUM(a.correct) FILTER (WHERE a.attempts_count = 1) AS first_correct
              FROM sessions s
              LEFT JOIN attempts a ON a.session_id = s.id
             GROUP BY s.level
             ORDER BY s.level
            """
        )
        out = []
        for level, rounds, first, first_correct in cur.fetchall():
            rounds = rounds or 0
            first = first or 0
            first_correct = first_correct or 0
            out.append({
                "level":    level,
                "rounds":   rounds,
                "accuracy": (first_correct / first * 100.0) if first else 0.0,
            })
        return out

    def daily(self, days: int = 7) -> list[dict]:
        """Per-day rounds and accuracy for the last `days` days,
        most recent first."""
        cur = self.conn.execute(
            f"""
            SELECT date(timestamp)                                 AS day,
                   COUNT(*)                                        AS rounds,
                   COUNT(*) FILTER (WHERE attempts_count = 1)      AS first,
                   SUM(correct) FILTER (WHERE attempts_count = 1)  AS first_correct
              FROM attempts
             WHERE timestamp >= date('now', '-{int(days)} days')
             GROUP BY day
             ORDER BY day DESC
            """
        )
        out = []
        for day, rounds, first, first_correct in cur.fetchall():
            first = first or 0
            first_correct = first_correct or 0
            out.append({
                "day":      day,
                "rounds":   rounds or 0,
                "accuracy": (first_correct / first * 100.0) if first else 0.0,
            })
        return out
