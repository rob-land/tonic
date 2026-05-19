# Tonic — Claude working notes

Functional ear-training app for GNOME desktop and Linux Mobile. Teaches relative pitch via the Benbassat method (cadence → note → identify scale degree → resolution).

**Authoritative spec:** [DESIGN.md](DESIGN.md). Read it before making non-trivial changes — roadmap, pedagogy, open questions, and risk register all live there.

## Code quality

A core goal is well-structured, readable code that follows idiomatic Python (PEP 8) and GNOME / libadwaita conventions; the cohort-shared [`STYLE_GUIDE.md`](STYLE_GUIDE.md) layers on top. When existing code doesn't meet that bar, refactor rather than perpetuate the pattern.

## Before making changes

Read [`STYLE_GUIDE.md`](STYLE_GUIDE.md) first when touching any of:

- Meson build files, the Flatpak manifest, or `requirements.txt`
- Anything under `data/ui/` or `data/icons/`
- New top-level Python files, or new modules under `src/<pkg>/`
- Imports — especially `import gi` / `gi.require_version`
- New launcher / `.in` substitution targets

The five-project unification (banter, clicker, finlit, jamjar, tonic)
established conventions that drift easily from intuition. The recurring
slip is reintroducing per-file `gi.require_version` blocks in new
modules; the launcher (`<project>.in`) is the single declaration site.

## Stack

- Python 3 + PyGObject (GTK 4 + libadwaita 1)
- FluidSynth via `pyfluidsynth` (`pip install --user pyfluidsynth`); the Flatpak bundles `GeneralUser-GS.sf2` at `/app/share/soundfonts/`. For host installs, auto-finds common GM soundfont paths under `/usr/share/`. Override with `TONIC_SOUNDFONT=/path/to.sf2`.
- App ID: `land.rob.tonic`. License: GPL-3.0-or-later.

## Layout (current — mid-v0.2)

```
meson.build                  Root build (APP_ID, conf, py_conf, subdirs)
build-aux/flatpak/
  land.rob.tonic.json        Flatpak manifest (bundles fluidsynth + GeneralUser-GS)
build-all.sh                 Multi-arch flatpak driver
fix-flatpak-deps.py          Tarball -> wheel patcher
requirements.txt             Python runtime deps (pyfluidsynth)
data/
  meson.build
  land.rob.tonic.gschema.xml
  land.rob.tonic.desktop.in  i18n.merge_file -> .desktop
  land.rob.tonic.metainfo.xml.in
  ui/
    meson.build              blueprint-compiler + gnome.compile_resources
    land.rob.tonic.gresource.xml
    *.blp                    Blueprint UI templates
po/
  LINGUAS, POTFILES.in, meson.build (no translations yet)
src/tonic/
  meson.build                tonic.in launcher + const.py.in + install_sources
  tonic.in                   Launcher (Meson-substituted)
  const.py.in                Build-time constants (Meson-substituted)
  __init__.py, __main__.py, main.py, window.py, practice_view.py
  audio/      theory.py, exercises.py (Levels 1–5), synth.py
  progress/   session.py (state machine; GObject signals), store.py (SQLite)
scripts/
  db_healthcheck.py
run.sh                       Dev launcher: meson install + run from _install/
```

Still deferred per roadmap: stats_view, preferences, `util/async_glue.py`.

App icons exist as placeholder SVGs at `data/icons/hicolor/{scalable,symbolic}/apps/land.rob.tonic*.svg` — replace with proper Adwaita-style assets before shipping.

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

- UI is defined in Blueprint files under `data/ui/*.blp`. Meson's
  `blueprint-compiler` custom_target compiles them to `.ui` and
  `gnome.compile_resources` bundles those into
  `share/tonic/land.rob.tonic.gresource`. Templates load via
  `@Gtk.Template(resource_path="/land/rob/tonic/ui/<name>.ui")`.
- `tonic.in` and `const.py.in` are Meson-substituted at build time;
  the launcher loads the GResource and execs the package. Don't
  hard-code paths in Python — use `tonic.const`.
- Audio scheduling goes through `Session._schedule()` (GLib timeouts, cancellable). Don't sleep or block the main loop.
- The `Session` is a `GObject.GObject` with signals: `state-changed`, `answer-result`, `score-changed`, `round-ready`, `round-complete(degree, user_answer, correct, attempts_count)`, `level-changed(int)`, `advance-suggested(int)`. UI subscribes; session never imports UI; `main.py` wires `round-complete`/`level-changed` into the SQLite `Store`.
- Pedagogy decisions (resolution-after-correct-only, block-chord cadence, etc.) follow DESIGN.md §8 tentative answers. If you're tempted to change one, check that section first.

## Smoke checks

```bash
PYTHONPATH=src python3 -c "from tonic.audio import theory; print(theory.cadence())"
PYTHONPATH=src python3 -c "from tonic.audio.synth import Synth; s=Synth(); s.start(); s.close()"
python3 scripts/db_healthcheck.py    # inspects $XDG_DATA_HOME/tonic/progress.db
```
