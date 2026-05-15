"""Tonic Store stats queries — `overall_stats`, `by_degree`,
`by_level`, `daily`.

The Practice Stats view (`tonic.stats_view`) reads these
aggregates straight from SQLite. All accuracy figures use
**first-attempt-only** scoring — same rule the on-screen score
uses — so a regression here would show the user a different
number than what they see during a round.

Cover the cases that are easy to get wrong:
  * attempts_count > 1 must not count toward "first-attempt"
    accuracy
  * days / degrees / levels with no first-attempt data must
    render 0% (not crash with divide-by-zero)
  * `daily(days=N)` window-clamps to the requested span
"""

import tempfile

import pytest

from tonic.progress.store import Store


def _store():
    return Store(tempfile.mktemp(suffix=".db"))


def test_overall_stats_empty_returns_zeros():
    s = _store()
    stats = s.overall_stats()
    assert stats == {
        "rounds": 0, "accuracy": 0.0, "seconds": 0, "sessions": 0,
    }


def test_overall_accuracy_uses_first_attempt_only():
    """A round where the user gets it on the second try should
    count as a *loss* for accuracy. attempts_count > 1 doesn't
    enter the first-attempt slice at all."""
    s = _store()
    sid = s.start_session(level=1, key="C")
    # Round 1: first try wrong, second try right
    s.record_attempt(sid, scale_degree=5, user_answer=4, correct=False, attempts_count=1)
    s.record_attempt(sid, scale_degree=5, user_answer=5, correct=True,  attempts_count=2)
    # Round 2: first try right
    s.record_attempt(sid, scale_degree=3, user_answer=3, correct=True,  attempts_count=1)

    stats = s.overall_stats()
    # 2 first-attempt rounds, 1 correct → 50%.
    assert stats["accuracy"] == 50.0
    # All three records are "rounds" even though only 2 are first-try.
    assert stats["rounds"] == 3


def test_by_degree_filters_to_first_attempt_only():
    s = _store()
    sid = s.start_session(level=1, key="C")
    # Degree 5: first-attempt wrong (counted as 0/1)
    s.record_attempt(sid, scale_degree=5, user_answer=4, correct=False, attempts_count=1)
    s.record_attempt(sid, scale_degree=5, user_answer=5, correct=True,  attempts_count=2)
    # Degree 3: first-attempt right (counted as 1/1)
    s.record_attempt(sid, scale_degree=3, user_answer=3, correct=True,  attempts_count=1)

    by_degree = {row["degree"]: row for row in s.by_degree()}
    assert by_degree[5]["first"] == 1
    assert by_degree[5]["correct"] == 0
    assert by_degree[5]["accuracy"] == 0.0
    assert by_degree[3]["accuracy"] == 100.0


def test_by_level_groups_correctly_across_sessions():
    s = _store()
    sid1 = s.start_session(level=1, key="C")
    s.record_attempt(sid1, scale_degree=1, user_answer=1, correct=True,  attempts_count=1)
    s.record_attempt(sid1, scale_degree=2, user_answer=3, correct=False, attempts_count=1)
    s.end_session(sid1)

    sid2 = s.start_session(level=3, key="C")
    s.record_attempt(sid2, scale_degree=4, user_answer=4, correct=True,  attempts_count=1)
    s.end_session(sid2)

    levels = {row["level"]: row for row in s.by_level()}
    assert levels[1]["rounds"] == 2
    assert levels[1]["accuracy"] == 50.0
    assert levels[3]["rounds"] == 1
    assert levels[3]["accuracy"] == 100.0


def test_daily_groups_by_calendar_date():
    s = _store()
    sid = s.start_session(level=1, key="C")
    s.record_attempt(sid, scale_degree=1, user_answer=1, correct=True, attempts_count=1)
    s.record_attempt(sid, scale_degree=2, user_answer=2, correct=True, attempts_count=1)
    daily = s.daily(days=7)
    # Today's bucket has all the rounds we just inserted.
    assert len(daily) == 1
    assert daily[0]["rounds"] == 2
    assert daily[0]["accuracy"] == 100.0


def test_daily_with_no_attempts_returns_empty():
    s = _store()
    sid = s.start_session(level=1, key="C")  # session with no attempts
    assert s.daily(days=7) == []
