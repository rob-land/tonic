from gi.repository import GLib, GObject

from tonic.audio import theory
from tonic.audio.exercises import LEVELS, Level, get_level, pick_degree
from tonic.audio.synth import Synth


CADENCE_TEMPO_BPM = 80
NOTE_VELOCITY = 80
CHORD_VELOCITY = 65

ADVANCE_MIN_ATTEMPTS = 10
ADVANCE_ACCURACY = 0.9


def _beat_ms(bpm: int) -> int:
    return int(60_000 / bpm)


class Session(GObject.GObject):
    """Drives the practice loop: cadence → note → answer → resolution.

    Audio events are scheduled via GLib timeouts so they stay synchronous
    with the GTK main loop and can be cancelled cleanly on skip/quit.
    """

    __gsignals__ = {
        "state-changed": (GObject.SignalFlags.RUN_FIRST, None, (str,)),
        "answer-result": (GObject.SignalFlags.RUN_FIRST, None, (bool, int, int)),
        "score-changed": (GObject.SignalFlags.RUN_FIRST, None, (int, int)),
        "round-ready": (GObject.SignalFlags.RUN_FIRST, None, ()),
        "round-complete": (GObject.SignalFlags.RUN_FIRST, None, (int, int, bool, int)),
        "advance-suggested": (GObject.SignalFlags.RUN_FIRST, None, (int,)),
        "level-changed": (GObject.SignalFlags.RUN_FIRST, None, (int,)),
    }

    STATES = (
        "IDLE",
        "PLAYING_CADENCE",
        "PLAYING_NOTE",
        "AWAITING_ANSWER",
        "PLAYING_RESOLUTION",
    )

    def __init__(self, synth: Synth, level_number: int = 1):
        super().__init__()
        self.synth = synth
        self.level: Level = get_level(level_number)
        self.tonic_midi = theory.TONIC_MIDI
        self.bpm = CADENCE_TEMPO_BPM
        self.state = "IDLE"
        self.current_degree: int | None = None
        self.previous_degree: int | None = None
        self.attempts_this_round = 0
        self._first_user_answer: int | None = None
        self.correct_count = 0
        self.incorrect_count = 0
        self._advance_prompted = False
        self._pending: list[int] = []

    def set_state(self, new_state: str) -> None:
        self.state = new_state
        self.emit("state-changed", new_state)

    def set_level(self, number: int) -> None:
        self._cancel_pending()
        self.synth.all_off()
        # Mid-cadence level change otherwise leaves us stuck in
        # PLAYING_CADENCE and the answer grid disabled until the next
        # round starts.
        self.set_state("IDLE")
        self.level = get_level(number)
        self.current_degree = None
        self.previous_degree = None
        self.correct_count = 0
        self.incorrect_count = 0
        self._first_user_answer = None
        self._advance_prompted = False
        self.emit("score-changed", 0, 0)
        self.emit("level-changed", number)

    def _next_level_number(self) -> int | None:
        nxt = self.level.number + 1
        return nxt if any(l.number == nxt for l in LEVELS) else None

    def _should_suggest_advance(self) -> bool:
        if self._advance_prompted or self._next_level_number() is None:
            return False
        total = self.correct_count + self.incorrect_count
        if total < ADVANCE_MIN_ATTEMPTS:
            return False
        return (self.correct_count / total) >= ADVANCE_ACCURACY

    def start_round(self) -> None:
        self._cancel_pending()
        self.current_degree = pick_degree(self.level, avoid=self.previous_degree)
        self.attempts_this_round = 0
        self._first_user_answer = None
        self._play_cadence_then_note()

    def replay_cadence(self) -> None:
        if self.current_degree is None:
            self.start_round()
            return
        self._cancel_pending()
        self._play_cadence_then_note()

    def skip(self) -> None:
        self._cancel_pending()
        self.synth.all_off()
        self.previous_degree = self.current_degree
        self.start_round()

    def submit_answer(self, degree: int) -> None:
        if self.state != "AWAITING_ANSWER" or self.current_degree is None:
            return
        self.attempts_this_round += 1
        if self._first_user_answer is None:
            self._first_user_answer = degree
        is_correct = degree == self.current_degree
        first_attempt = self.attempts_this_round == 1
        if is_correct:
            if first_attempt:
                self.correct_count += 1
            self.emit("answer-result", True, self.current_degree, degree)
            self.emit("score-changed", self.correct_count, self.incorrect_count)
            self.emit(
                "round-complete",
                self.current_degree,
                self._first_user_answer,
                self._first_user_answer == self.current_degree,
                self.attempts_this_round,
            )
            self._play_resolution_then_next()
        else:
            if first_attempt:
                self.incorrect_count += 1
                self.emit("score-changed", self.correct_count, self.incorrect_count)
            self.emit("answer-result", False, self.current_degree, degree)

    def shutdown(self) -> None:
        self._cancel_pending()
        self.synth.all_off()

    def _cancel_pending(self) -> None:
        # Snapshot-then-clear so a wrapper firing concurrently doesn't
        # mutate the list mid-iteration; ignore already-removed source
        # ids (the wrapper's finally branch may have just popped them).
        pending, self._pending = self._pending, []
        for src_id in pending:
            try:
                GLib.source_remove(src_id)
            except Exception:
                pass

    def _schedule(self, delay_ms: int, fn) -> None:
        def wrapper(*_):
            try:
                fn()
            finally:
                if src_id in self._pending:
                    self._pending.remove(src_id)
            return False
        src_id = GLib.timeout_add(max(1, delay_ms), wrapper)
        self._pending.append(src_id)

    def _play_cadence_then_note(self) -> None:
        beat = _beat_ms(self.bpm)
        chord_hold = int(beat * 0.85)
        self.set_state("PLAYING_CADENCE")
        chords = theory.cadence(self.tonic_midi)

        for i, chord in enumerate(chords):
            on_at = i * beat
            off_at = on_at + chord_hold
            self._schedule(on_at, lambda c=chord: self.synth.chord_on(c.notes, CHORD_VELOCITY))
            self._schedule(off_at, lambda c=chord: self.synth.chord_off(c.notes))

        cadence_total = len(chords) * beat
        gap = beat
        note_at = cadence_total + gap
        note_off_at = note_at + int(beat * 1.4)

        midi = theory.note_for_degree(self.current_degree, self.tonic_midi)
        self._schedule(note_at, self._on_play_note_start)
        self._schedule(note_at, lambda: self.synth.note_on(midi, NOTE_VELOCITY))
        self._schedule(note_off_at, lambda: self.synth.note_off(midi))
        self._schedule(note_off_at, self._on_await_answer)

    def _on_play_note_start(self) -> None:
        self.set_state("PLAYING_NOTE")

    def _on_await_answer(self) -> None:
        self.set_state("AWAITING_ANSWER")

    def _play_resolution_then_next(self) -> None:
        self.set_state("PLAYING_RESOLUTION")
        beat = _beat_ms(self.bpm)
        step = int(beat * 0.55)
        hold = int(step * 0.85)
        notes = theory.resolution(self.current_degree, self.tonic_midi)
        for i, m in enumerate(notes):
            on_at = i * step
            off_at = on_at + hold
            self._schedule(on_at, lambda n=m: self.synth.note_on(n, NOTE_VELOCITY))
            self._schedule(off_at, lambda n=m: self.synth.note_off(n))
        end_at = len(notes) * step + beat
        self._schedule(end_at, self._on_round_done)

    def _on_round_done(self) -> None:
        self.previous_degree = self.current_degree
        self.set_state("IDLE")
        if self._should_suggest_advance():
            self._advance_prompted = True
            self.emit("advance-suggested", self._next_level_number())
        else:
            self.emit("round-ready")
