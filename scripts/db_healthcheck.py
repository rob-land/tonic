#!/usr/bin/env python3
"""Inspect the Tonic SQLite progress DB and report anomalies.

Usage: scripts/db_healthcheck.py [--db PATH]
Defaults to $XDG_DATA_HOME/tonic/progress.db (or ~/.local/share/tonic/progress.db).
Exits 0 if clean, 1 if any anomalies are found.
"""
import argparse
import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path


# Sessions longer than this are suspicious — DESIGN §8.5 calls for a 5-min idle cutoff.
LONG_DURATION_SECONDS = 60 * 60


def default_db_path() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return Path(base) / "tonic" / "progress.db"


def is_iso8601(s: str) -> bool:
    try:
        datetime.fromisoformat(s)
        return True
    except (ValueError, TypeError):
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", type=Path, default=default_db_path())
    args = ap.parse_args()

    if not args.db.exists():
        print(f"FAIL  database not found: {args.db}")
        return 1

    print(f"DB:   {args.db}")
    conn = sqlite3.connect(str(args.db))
    cur = conn.cursor()

    anomalies: list[str] = []

    sessions_count = cur.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    attempts_count = cur.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
    print(f"Rows: sessions={sessions_count}  attempts={attempts_count}")

    orphans = cur.execute(
        "SELECT COUNT(*) FROM attempts a "
        "LEFT JOIN sessions s ON s.id = a.session_id "
        "WHERE s.id IS NULL"
    ).fetchone()[0]
    if orphans:
        anomalies.append(f"{orphans} attempt rows reference a missing session_id")

    null_session = cur.execute(
        "SELECT COUNT(*) FROM attempts WHERE session_id IS NULL"
    ).fetchone()[0]
    if null_session:
        anomalies.append(f"{null_session} attempt rows have NULL session_id")

    bad_started = []
    bad_ended = []
    for sid, started, ended in cur.execute(
        "SELECT id, started_at, ended_at FROM sessions"
    ):
        if not is_iso8601(started):
            bad_started.append((sid, started))
        if ended is not None and not is_iso8601(ended):
            bad_ended.append((sid, ended))
    if bad_started:
        anomalies.append(f"{len(bad_started)} sessions with malformed started_at, e.g. {bad_started[:3]}")
    if bad_ended:
        anomalies.append(f"{len(bad_ended)} sessions with malformed ended_at, e.g. {bad_ended[:3]}")

    bad_attempt_ts = cur.execute(
        "SELECT id, timestamp FROM attempts"
    ).fetchall()
    bad_attempt_ts = [(i, t) for i, t in bad_attempt_ts if not is_iso8601(t)]
    if bad_attempt_ts:
        anomalies.append(
            f"{len(bad_attempt_ts)} attempts with malformed timestamp, e.g. {bad_attempt_ts[:3]}"
        )

    neg_dur = cur.execute(
        "SELECT id, duration_seconds FROM sessions "
        "WHERE duration_seconds IS NOT NULL AND duration_seconds < 0"
    ).fetchall()
    if neg_dur:
        anomalies.append(f"{len(neg_dur)} sessions with negative duration: {neg_dur[:3]}")

    unended = cur.execute(
        "SELECT COUNT(*) FROM sessions WHERE ended_at IS NULL"
    ).fetchone()[0]
    if unended:
        # Most recent unended is OK if app is currently running; >1 means past shutdowns missed end_session.
        anomalies.append(f"{unended} sessions with NULL ended_at (only 1 is expected if app is running)")

    long_runs = cur.execute(
        "SELECT id, level, duration_seconds FROM sessions "
        "WHERE duration_seconds IS NOT NULL AND duration_seconds > ? "
        "ORDER BY duration_seconds DESC LIMIT 5",
        (LONG_DURATION_SECONDS,),
    ).fetchall()
    if long_runs:
        anomalies.append(
            f"{len(long_runs)} sessions over {LONG_DURATION_SECONDS}s (idle cutoff likely missing): {long_runs}"
        )

    print()
    print("Attempts per level:")
    rows = cur.execute(
        "SELECT s.level, COUNT(*) AS n, "
        "       SUM(a.correct) AS correct "
        "  FROM attempts a JOIN sessions s ON s.id = a.session_id "
        " GROUP BY s.level ORDER BY s.level"
    ).fetchall()
    if not rows:
        print("  (none)")
    for level, n, correct in rows:
        pct = f"{round(100 * (correct or 0) / n)}%" if n else "—"
        print(f"  level {level}: {n} attempts, {correct or 0} first-try correct ({pct})")

    print()
    if anomalies:
        print(f"ANOMALIES ({len(anomalies)}):")
        for a in anomalies:
            print(f"  - {a}")
        return 1
    print("OK — no anomalies detected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
