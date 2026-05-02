from dataclasses import dataclass

TONIC_MIDI = 60

MAJOR_SCALE_SEMITONES = (0, 2, 4, 5, 7, 9, 11)

SOLFEGE_MAJOR = {
    0: "do",
    1: "ra",
    2: "re",
    3: "me",
    4: "mi",
    5: "fa",
    6: "fi",
    7: "sol",
    8: "le",
    9: "la",
    10: "te",
    11: "ti",
}

NUMBERS_MAJOR = {
    0: "1",
    1: "♭2",
    2: "2",
    3: "♭3",
    4: "3",
    5: "4",
    6: "♯4",
    7: "5",
    8: "♭6",
    9: "6",
    10: "♭7",
    11: "7",
}


@dataclass(frozen=True)
class Chord:
    """MIDI notes played simultaneously."""
    notes: tuple[int, ...]


def cadence(tonic_midi: int = TONIC_MIDI) -> list[Chord]:
    """I–IV–V–I in major with smooth voice leading around the tonic.

    Voicings (C major shown): I=C-E-G, IV=C-F-A, V=B-D-G, I=C-E-G.
    """
    t = tonic_midi
    return [
        Chord((t + 0, t + 4, t + 7)),
        Chord((t + 0, t + 5, t + 9)),
        Chord((t - 1, t + 2, t + 7)),
        Chord((t + 0, t + 4, t + 7)),
    ]


def note_for_degree(degree: int, tonic_midi: int = TONIC_MIDI) -> int:
    return tonic_midi + degree


def label_for_degree(degree: int, style: str = "solfege") -> str:
    table = SOLFEGE_MAJOR if style == "solfege" else NUMBERS_MAJOR
    return table[degree % 12]


def resolution(degree: int, tonic_midi: int = TONIC_MIDI) -> list[int]:
    """Stepwise diatonic walk from the given degree down to the nearest tonic.

    Always includes the starting note and ends on a tonic. Chromatic degrees
    snap down to the nearest scale tone before continuing.
    """
    if degree % 12 == 0:
        return [tonic_midi + degree]

    scale = list(MAJOR_SCALE_SEMITONES)
    if degree % 12 in scale:
        idx = scale.index(degree % 12)
        steps = scale[: idx + 1][::-1]
    else:
        below = max(s for s in scale if s < degree % 12)
        idx = scale.index(below)
        steps = [degree % 12] + scale[: idx + 1][::-1]

    octave_offset = (degree // 12) * 12
    return [tonic_midi + octave_offset + s for s in steps]
