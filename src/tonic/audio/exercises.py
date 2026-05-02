import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Level:
    number: int
    name: str
    degrees: tuple[int, ...]


LEVELS = [
    Level(1, "do – fa", (0, 2, 4, 5)),
    Level(2, "do – sol", (0, 2, 4, 5, 7)),
    Level(3, "full diatonic", (0, 2, 4, 5, 7, 9, 11)),
    Level(4, "diatonic + ♯4, ♭7", (0, 2, 4, 5, 6, 7, 9, 10, 11)),
    Level(5, "full chromatic", tuple(range(12))),
]


def get_level(number: int) -> Level:
    for lvl in LEVELS:
        if lvl.number == number:
            return lvl
    raise ValueError(f"unknown level {number}")


def pick_degree(level: Level, avoid: int | None = None) -> int:
    """Pick a random degree from the level's pool, avoiding immediate repeats
    when the pool has more than one note."""
    pool = [d for d in level.degrees if d != avoid] or list(level.degrees)
    return random.choice(pool)
