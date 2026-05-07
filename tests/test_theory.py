"""Tests for tonic.audio.theory — pitch math, scale degrees, cadence/resolution."""

from tonic.audio.theory import (
    MAJOR_SCALE_SEMITONES,
    NUMBERS_MAJOR,
    SOLFEGE_MAJOR,
    TONIC_MIDI,
    Chord,
    cadence,
    label_for_degree,
    note_for_degree,
    resolution,
)


# --- cadence -------------------------------------------------------

def test_cadence_default_returns_four_chords():
    chords = cadence()
    assert len(chords) == 4
    assert all(isinstance(c, Chord) for c in chords)


def test_cadence_C_major_voicing():
    """I-IV-V-I in C: C-E-G, C-F-A, B-D-G, C-E-G."""
    chords = cadence(60)
    assert chords[0].notes == (60, 64, 67)  # C E G
    assert chords[1].notes == (60, 65, 69)  # C F A (IV)
    assert chords[2].notes == (59, 62, 67)  # B D G (V)
    assert chords[3].notes == (60, 64, 67)  # C E G (I)


def test_cadence_transposes_uniformly():
    """Shifting tonic shifts every chord by the same interval."""
    base = cadence(60)
    shifted = cadence(67)
    for b, s in zip(base, shifted):
        assert tuple(n + 7 for n in b.notes) == s.notes


# --- note_for_degree -----------------------------------------------

def test_note_for_degree_zero_is_tonic():
    assert note_for_degree(0) == TONIC_MIDI
    assert note_for_degree(0, tonic_midi=72) == 72


def test_note_for_degree_offsets_added():
    assert note_for_degree(7) == TONIC_MIDI + 7
    assert note_for_degree(12) == TONIC_MIDI + 12


# --- label_for_degree ----------------------------------------------

def test_label_solfege_default():
    assert label_for_degree(0) == "do"
    assert label_for_degree(7) == "sol"
    assert label_for_degree(11) == "ti"


def test_label_numbers():
    assert label_for_degree(0, style="numbers") == "1"
    assert label_for_degree(7, style="numbers") == "5"
    assert label_for_degree(1, style="numbers") == "♭2"


def test_label_octave_equivalence():
    """Labels are mod-12 — degree 12 reads the same as degree 0."""
    for d in range(12):
        assert label_for_degree(d) == label_for_degree(d + 12)
        assert label_for_degree(d) == label_for_degree(d + 24)


# --- resolution ----------------------------------------------------

def test_resolution_from_tonic_is_just_tonic():
    """Degree 0 is already the tonic — single-note 'walk'."""
    assert resolution(0) == [TONIC_MIDI]


def test_resolution_diatonic_steps_down():
    """From mi (degree 4): mi → re → do."""
    assert resolution(4) == [
        TONIC_MIDI + 4,  # mi
        TONIC_MIDI + 2,  # re
        TONIC_MIDI,      # do
    ]


def test_resolution_from_seven():
    """sol → fa → mi → re → do."""
    assert resolution(7) == [
        TONIC_MIDI + 7,
        TONIC_MIDI + 5,
        TONIC_MIDI + 4,
        TONIC_MIDI + 2,
        TONIC_MIDI,
    ]


def test_resolution_chromatic_includes_starting_note():
    """Non-diatonic degrees still include the starting note as the first entry."""
    walk = resolution(1)  # ♭2 — chromatic
    assert walk[0] == TONIC_MIDI + 1
    assert walk[-1] == TONIC_MIDI


def test_resolution_always_ends_on_tonic():
    """Every walk lands on the nearest tonic (mod 12)."""
    for d in range(1, 12):
        walk = resolution(d)
        assert walk[-1] % 12 == TONIC_MIDI % 12


def test_resolution_starts_on_starting_degree():
    for d in range(12):
        walk = resolution(d)
        assert walk[0] == TONIC_MIDI + d


# --- mapping invariants --------------------------------------------

def test_solfege_and_numbers_cover_all_chromatic_degrees():
    assert set(SOLFEGE_MAJOR) == set(range(12))
    assert set(NUMBERS_MAJOR) == set(range(12))


def test_major_scale_has_seven_notes():
    assert len(MAJOR_SCALE_SEMITONES) == 7
