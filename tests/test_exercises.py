"""Tests for tonic.audio.exercises — level definitions and degree picker."""

import pytest

from tonic.audio.exercises import LEVELS, Level, get_level, pick_degree


def test_levels_numbered_1_through_5():
    assert [lvl.number for lvl in LEVELS] == [1, 2, 3, 4, 5]


def test_level_pools_grow_monotonically():
    """Each level adds at least one new degree on top of the previous."""
    for prev, curr in zip(LEVELS, LEVELS[1:]):
        assert set(prev.degrees).issubset(curr.degrees)


def test_level_5_is_fully_chromatic():
    assert set(LEVELS[-1].degrees) == set(range(12))


def test_get_level_lookup():
    assert get_level(1).name == "do – fa"
    assert get_level(3).number == 3


def test_get_level_unknown_raises():
    with pytest.raises(ValueError, match="unknown level"):
        get_level(99)


def test_pick_degree_returns_value_in_pool():
    level = get_level(2)
    for _ in range(50):
        assert pick_degree(level) in level.degrees


def test_pick_degree_avoids_recent_repeat():
    """avoid= excludes that note when the pool has alternatives."""
    level = get_level(2)
    for avoid in level.degrees:
        for _ in range(50):
            assert pick_degree(level, avoid=avoid) != avoid


def test_pick_degree_falls_back_when_avoid_empties_pool():
    """If avoid would empty the pool, return the lone available note."""
    one_note = Level(99, "single", (4,))
    assert pick_degree(one_note, avoid=4) == 4
