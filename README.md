# Tonic

A functional ear-training app for GNOME desktop and Linux Mobile.
Teaches relative pitch via the Benbassat method: cadence → note →
identify scale degree → resolution.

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
- **Audio**: FluidSynth via `pyfluidsynth`, with `GeneralUser-GS.sf2` (bundled by the Flatpak; host installs auto-find common GM soundfonts under `/usr/share/`)
- **Storage**: GSettings (current level), SQLite (sessions/attempts) at
  `$XDG_DATA_HOME/tonic/progress.db`
- **App ID**: `land.rob.Tonic`
- **License**: GPL-3.0-or-later

## How it was made

> ⚠️ **Honest disclosure**: Every line of code in this project was written
> by [Claude.ai](https://claude.ai) (Anthropic's AI assistant). I apologise
> in advance for the AI slop. Pull requests that fix the inevitable weird
> decisions are very welcome.

## Run

```sh
pip install --user pyfluidsynth
./run.sh
```

`run.sh` runs `meson setup`/`meson install` into `_install/`, then
launches the installed `tonic` binary with `PYTHONPATH`,
`GSETTINGS_SCHEMA_DIR`, and `XDG_DATA_DIRS` pointed at the local
prefix.

Override the soundfont with `TONIC_SOUNDFONT=/path/to.sf2`.

## Keyboard

| Key      | Action                  |
|----------|-------------------------|
| Space    | Replay the cadence      |
| S        | Skip the current note   |
| Ctrl+Q   | Quit                    |

## Project layout

```
meson.build                  Root Meson build
build-aux/flatpak/           Flatpak manifest + generated python3-deps
build-all.sh                 Multi-arch flatpak driver
fix-flatpak-deps.py          Tarball -> wheel patcher
data/
  meson.build
  land.rob.Tonic.gschema.xml
  land.rob.Tonic.desktop.in, land.rob.Tonic.metainfo.xml.in
  ui/*.blp                   Blueprint templates -> .ui at build
po/                          Translation infrastructure
src/tonic/
  tonic.in                   Launcher (Meson-substituted)
  const.py.in                Build-time constants
  __init__.py, __main__.py, main.py, window.py, practice_view.py
  audio/, progress/
scripts/db_healthcheck.py
run.sh                       Dev launcher: meson install + run
```

Still deferred per roadmap: stats view, preferences
window, FluidSynth + soundfont packaging inside the Flatpak.

## More

- [`DESIGN.md`](DESIGN.md) — pedagogy, roadmap, open questions, risk
  register. Read this before making non-trivial changes.
- [`CLAUDE.md`](CLAUDE.md) — Claude working notes, conventions, smoke
  checks.
