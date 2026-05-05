# Tonic — Claude working notes

Functional ear-training app for GNOME desktop and Linux Mobile. Teaches relative pitch via the Benbassat method (cadence → note → identify scale degree → resolution).

**Authoritative spec:** [DESIGN.md](DESIGN.md). Read it before making non-trivial changes — roadmap, pedagogy, open questions, and risk register all live there.

## Stack

- Python 3 + PyGObject (GTK 4 + libadwaita 1)
- FluidSynth via `pyfluidsynth` (`pip install --user pyfluidsynth`); auto-finds `/usr/share/soundfonts/FluidR3_GM.sf2`. Override with `TONIC_SOUNDFONT=/path/to.sf2`.
- App ID: `land.rob.Tonic`. License: GPL-3.0-or-later.

## Layout (current — mid-v0.2)

```
src/tonic/
  __init__.py, __main__.py, main.py, window.py, practice_view.py
  audio/    theory.py (cadence, resolution, solfege), exercises.py (Levels 1–5), synth.py
  progress/ session.py (state machine; GObject signals), store.py (SQLite)
data/       land.rob.Tonic.gschema.xml, land.rob.Tonic.desktop
data/ui/    *.blp Blueprint UI templates (compiled to .ui at run time)
scripts/    db_healthcheck.py
run.sh      compiles .blp -> .ui and the GSettings schema, sets PYTHONPATH=src + GSETTINGS_SCHEMA_DIR, launches python3 -m tonic
```

Still deferred per roadmap: `po/`, `meson.build`, GResource bundle, stats_view, preferences, `util/async_glue.py`, app icon SVGs, AppStream metainfo, Flatpak manifest.

Remote: `ssh://git@codeberg.org/robland/Tonic.git` (branch `main`).

## Run

```bash
./run.sh
```

Welcome screen shows an `Adw.StatusPage` with a level dropdown; **Start** enters the practice view. Cadence plays → single note → answer. First-attempt-only scoring; keep guessing until correct; resolution plays after correct. After ≥10 attempts at ≥90% accuracy, the session prompts to advance to the next level. Current level is persisted via GSettings; sessions/attempts are written to `$XDG_DATA_HOME/tonic/progress.db`.

Keyboard: **Space** replays cadence, **S** skips, **Ctrl+Q** quits. Hamburger menu → About.

## Status

- **v0.1 walking skeleton — done.**
- **v0.2 — mostly done.** Levels 1–5 in `exercises.LEVELS`, GSettings (`current-level`), auto-advance prompt, SQLite store wired into the app lifecycle. Welcome StatusPage + primary menu + About dialog landed as a HIG polish pass.
- **v0.2 remaining:** none of the original roadmap items left; possible nice-to-haves (instrument/tempo settings, key auto/random) belong to v0.3.
- **Next per roadmap:** v0.3 — stats view, full preferences window, AdwBreakpoint for Phosh, solfege ↔ numbers toggle. Then v0.4 minor/chromatic, v1.0 Flathub.

When the user asks to "implement X," check where X sits on the roadmap and scope to the next open milestone — not the whole design.

## Conventions

- UI is defined in Blueprint files under `data/ui/*.blp`. `run.sh` compiles them to `.ui` before launch; the Python classes use `@Gtk.Template(filename=…)` to load them. The compiled `.ui` files are gitignored. There is no GResource bundle yet — that arrives with the Meson/Flatpak packaging in a later milestone.
- Audio scheduling goes through `Session._schedule()` (GLib timeouts, cancellable). Don't sleep or block the main loop.
- The `Session` is a `GObject.GObject` with signals: `state-changed`, `answer-result`, `score-changed`, `round-ready`, `round-complete(degree, user_answer, correct, attempts_count)`, `level-changed(int)`, `advance-suggested(int)`. UI subscribes; session never imports UI; `main.py` wires `round-complete`/`level-changed` into the SQLite `Store`.
- Pedagogy decisions (resolution-after-correct-only, block-chord cadence, etc.) follow DESIGN.md §8 tentative answers. If you're tempted to change one, check that section first.

## Smoke checks

```bash
PYTHONPATH=src python3 -c "from tonic.audio import theory; print(theory.cadence())"
PYTHONPATH=src python3 -c "from tonic.audio.synth import Synth; s=Synth(); s.start(); s.close()"
python3 scripts/db_healthcheck.py    # inspects $XDG_DATA_HOME/tonic/progress.db
```
