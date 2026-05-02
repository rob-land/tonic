# Tonic — Claude working notes

Functional ear-training app for GNOME desktop and Linux Mobile. Teaches relative pitch via the Benbassat method (cadence → note → identify scale degree → resolution).

**Authoritative spec:** [DESIGN.md](DESIGN.md). Read it before making non-trivial changes — roadmap, pedagogy, open questions, and risk register all live there.

## Stack

- Python 3 + PyGObject (GTK 4 + libadwaita 1)
- FluidSynth via `pyfluidsynth` (`pip install --user pyfluidsynth`); auto-finds `/usr/share/soundfonts/FluidR3_GM.sf2`. Override with `TONIC_SOUNDFONT=/path/to.sf2`.
- App ID: `land.rob.Tonic`. License: GPL-3.0-or-later.

## Layout (current — v0.1)

```
src/tonic/
  __init__.py, __main__.py, main.py, window.py, practice_view.py
  audio/    theory.py (cadence, resolution, solfege), exercises.py (Levels), synth.py
  progress/ session.py (state machine; GObject signals)
run.sh      sets PYTHONPATH=src and launches python3 -m tonic
```

The design's full layout (data/, po/, meson.build, GResource UI files, stats_view, preferences, progress/store.py SQLite, util/async_glue.py) is deferred per roadmap.

## Run

```bash
./run.sh
```

Click **Start** to begin. Cadence plays → single note → click solfege answer. First-attempt-only scoring; keep guessing until correct; resolution plays after correct.

## Status

- **v0.1 walking skeleton — done.** Hardcoded Level 1 (do/re/mi/fa in C major), audio, scoring. No persistence.
- **Next per roadmap:** v0.2 — wire levels 2–5, auto-advance at 90%, GSettings preferences, SQLite session store. Then v0.3 polish/adaptive, v0.4 minor+chromatic, v1.0 Flathub.

When the user asks to "implement X," check where X sits on the roadmap and scope to the next open milestone — not the whole design.

## Conventions

- UI is currently constructed programmatically in Python. `.ui` XML + GResource is a v0.3 polish task; don't introduce it earlier just because the design mentions it.
- Audio scheduling goes through `Session._schedule()` (GLib timeouts, cancellable). Don't sleep or block the main loop.
- The `Session` is a `GObject.GObject` with signals: `state-changed`, `answer-result`, `score-changed`, `round-ready`. UI subscribes; session never imports UI.
- Pedagogy decisions (resolution-after-correct-only, block-chord cadence, etc.) follow DESIGN.md §8 tentative answers. If you're tempted to change one, check that section first.

## Smoke checks

```bash
PYTHONPATH=src python3 -c "from tonic.audio import theory; print(theory.cadence())"
PYTHONPATH=src python3 -c "from tonic.audio.synth import Synth; s=Synth(); s.start(); s.close()"
```
