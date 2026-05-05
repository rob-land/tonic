# Tonic

A functional ear-training app for GNOME desktop and Linux Mobile.
Teaches relative pitch via the Benbassat method: cadence → note →
identify scale degree → resolution.

> ⚠️ **Honest disclosure**: Every line of code in this project was
> written by [Claude.ai](https://claude.ai) (Anthropic's AI assistant).
> I apologise in advance for the AI slop. Pull requests that fix the
> inevitable weird decisions are very welcome.

---

## What it does

Plays a brief I–IV–V–I cadence to establish a key, then plays a single
note. You answer which scale degree it is (1–7, plus tonic resolutions
above and below). Tonic plays the resolution after a correct answer so
your ear hears the gravitational pull each degree has back to the
tonic. First-attempt-only scoring; keep guessing until correct.

Levels 1–5 introduce degrees progressively (3, 5 → 1, 4 → 2, 6, 7 →
chromatic). After ≥10 attempts at ≥90% accuracy the app prompts you to
advance.

## Tech stack

- **Language**: Python 3.10+
- **UI toolkit**: GTK 4 + libadwaita 1 (PyGObject)
- **Audio**: FluidSynth via `pyfluidsynth`, with `FluidR3_GM.sf2`
- **Storage**: GSettings (current level), SQLite (sessions/attempts) at
  `$XDG_DATA_HOME/tonic/progress.db`
- **App ID**: `land.rob.Tonic`
- **License**: GPL-3.0-or-later

## Run

```sh
pip install --user pyfluidsynth
./run.sh
```

`run.sh` compiles the Blueprint UI templates and the GSettings schema,
sets `PYTHONPATH=src` and
`GSETTINGS_SCHEMA_DIR`, and launches `python3 -m tonic`.

Override the soundfont with `TONIC_SOUNDFONT=/path/to.sf2`.

## Keyboard

| Key      | Action                  |
|----------|-------------------------|
| Space    | Replay the cadence      |
| S        | Skip the current note   |
| Ctrl+Q   | Quit                    |

## Project layout

```
src/tonic/
  __init__.py, __main__.py, main.py, window.py, practice_view.py
  audio/      theory, exercises, synth
  progress/   session (state machine), store (SQLite)
data/         GSettings schema, .desktop file
data/ui/      *.blp Blueprint UI templates
scripts/      db_healthcheck.py
run.sh        dev launcher
```

Still deferred per roadmap: `po/`, `meson.build`, GResource bundle,
stats view, preferences window, AppStream metainfo, Flatpak manifest.

## More

- [`DESIGN.md`](DESIGN.md) — pedagogy, roadmap, open questions, risk
  register. Read this before making non-trivial changes.
- [`CLAUDE.md`](CLAUDE.md) — Claude working notes, conventions, smoke
  checks.
