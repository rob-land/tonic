# Tonic — Design Document

A GTK4/libadwaita functional ear training application for GNOME desktop and Linux Mobile.

**Working name:** Tonic
**Suggested app ID:** `land.rob.tonic`
**License:** GPL-3.0-or-later
**Status:** Design phase

---

## 1. Overview

Tonic is an open-source ear training app that teaches **relative pitch** — the ability to recognize a played note within an established tonal context. It is a faithful reimplementation of the *Functional Ear Trainer* method pioneered by Alain Benbassat (and previously implemented as open source on iOS by Bemol).

Unlike interval-recognition apps, which train you to compare two notes in isolation, functional ear training establishes a key first (via a I–IV–V–I cadence), then plays a single note. The learner identifies the note by its **scale degree** — its function within the key — rather than by absolute pitch or interval distance from another note. After each answer, a short resolution melody walks the note back to the nearest tonic, cementing the relationship in the ear.

This method tracks how working musicians actually hear: not as floating intervals, but as notes with personalities defined by where they sit in a key.

### Goals

- A native, adaptive GNOME app that runs identically on desktop and Linux phones.
- Faithful implementation of the Benbassat method, including progressive levels and the cadence/resolution structure.
- Pleasant musical sound (real instrument timbres, not just sine waves).
- Distraction-free, low-pressure UI — practice should feel like a calm session, not a quiz.
- Offline-first, no accounts, no telemetry.

### Non-goals

- Interval recognition exercises (out-of-context, ineffective per the method).
- Melodic dictation or sight-singing.
- Music theory instruction. We assume the user knows what a major scale is.
- Web/mobile-first frameworks. This is a native GNOME app.

---

## 2. Pedagogical Model

The exercise loop is the same at every level:

1. **Establish key.** Play a I–IV–V–I cadence in the current key (default: C major).
2. **Present note.** Play a randomly chosen note from the current level's pool.
3. **Solicit answer.** User taps the scale degree they think they heard.
4. **Resolve.** Play a short stepwise melody from the answered note down (or up) to the nearest tonic. This applies whether the answer was right or wrong — the resolution is the teaching moment.
5. **Score.** Track correct/incorrect, update accuracy.
6. **Loop.** Repeat. After ~10 attempts at ≥90% accuracy, prompt the user to advance to the next level.

### Level progression

| Level | Pool | Notes |
|-------|------|-------|
| 1 | Major scale degrees 1–4 | do, re, mi, fa |
| 2 | Major scale degrees 1–5 | + sol |
| 3 | Major scale degrees 1–7 | + la, ti |
| 4 | Major + chromatic neighbors | adds ♭2, ♭3, ♯4, ♭6, ♭7 progressively |
| 5 | Full chromatic in major | all 12 notes |
| 6+ | Minor key (natural), same progression | shifts to A minor / C minor depending on user choice |
| 7+ | All 12 major and minor keys | random key per session |

Levels are stored as data, not code, so the progression can be tuned without recompiling.

### Answer representation

Two display modes, user-selectable:

- **Solfege (movable do):** do, re, mi, fa, sol, la, ti — and chromatic syllables (di, ra, ri, me, etc.).
- **Scale degrees:** 1, 2, 3, 4, 5, 6, 7 — and ♭2, ♯2, ♭3, ♯4, ♭5, ♭6, ♭7.

Solfege is the default because it maps cleanly to the resolution melodies (which are sung-friendly).

---

## 3. Architecture

### Tech stack

- **Language:** Python 3 with PyGObject. (Same stack as Clicker — proven, packageable, fast iteration. Rust is an option later if performance demands it; for an audio-light app it doesn't.)
- **UI:** GTK 4, libadwaita 1.5+
- **Audio:** FluidSynth via `pyfluidsynth`, with a bundled GM SoundFont (GeneralUser GS, public domain).
- **Build system:** Meson + Ninja
- **Resources:** GResource for UI XML and icons
- **Settings:** GSettings (`land.rob.tonic.gschema.xml`)
- **Persistence:** SQLite via stdlib `sqlite3`, stored in `GLib.get_user_data_dir()`
- **Packaging:** Flatpak (`org.gnome.Platform//50`), with aarch64 build for Linux Mobile
- **i18n:** gettext

### Module layout

```
tonic/
├── meson.build
├── data/
│   ├── land.rob.tonic.gschema.xml.in
│   ├── land.rob.tonic.desktop.in
│   ├── land.rob.tonic.metainfo.xml.in
│   ├── icons/
│   ├── soundfonts/GeneralUser-GS.sf2  (bundled by the Flatpak manifest, not committed)
│   └── resources/
│       ├── window.ui
│       ├── practice_view.ui
│       ├── stats_view.ui
│       └── preferences.ui
├── src/tonic/
│   ├── __init__.py
│   ├── main.py              # Application class, command-line entry
│   ├── window.py            # Main AdwApplicationWindow
│   ├── practice_view.py     # The core exercise UI
│   ├── stats_view.py        # Accuracy charts, session history
│   ├── preferences.py       # AdwPreferencesWindow
│   ├── audio/
│   │   ├── synth.py         # FluidSynth wrapper, voice/instrument selection
│   │   ├── theory.py        # Notes, intervals, scales, cadence patterns
│   │   └── exercises.py     # Level definitions, note picker, resolution generator
│   ├── progress/
│   │   ├── session.py       # Per-session state machine
│   │   └── store.py         # SQLite persistence
│   └── util/
│       └── async_glue.py    # asyncio↔GLib bridging (cf. Clicker)
└── po/
```

### Audio pipeline

FluidSynth runs on a background thread, owning its own audio driver (PipeWire on modern systems, falls back to PulseAudio). The Python side speaks to it via MIDI-style note_on/note_off calls.

```
PracticeView
    └─→ ExerciseSession (state machine)
            └─→ Synth (pyfluidsynth wrapper)
                    └─→ FluidSynth thread → PipeWire/PulseAudio
```

Why FluidSynth over GStreamer's `audiotestsrc`:

- Real instrument timbres (piano, guitar, strings) make practice pleasant and match the timbre-invariance discussion that motivated this project.
- Sample-accurate MIDI scheduling makes cadence rhythm consistent.
- Soundfonts are swappable — power users can drop in their own `.sf2`.
- Cross-platform within Flatpak runtime; PipeWire portal handles the host audio.

The bundled SoundFont (GeneralUser GS, public domain, ~30 MB) is downloaded by `flatpak-builder` from a pinned commit on `mrbumpy409/GeneralUser-GS` and installed to `/app/share/soundfonts/`. Tonic plays one note at a time for ear training, so a 30 MB GM soundfont is plenty without resorting to the 140 MB FluidR3 — and the public-domain license keeps redistribution unambiguous.

### State machine

Each practice session is a small async state machine:

```
IDLE → PLAYING_CADENCE → AWAITING_NOTE → PLAYING_NOTE → AWAITING_ANSWER
   ↑                                                          │
   │                                                          ▼
   └──────────────── PLAYING_RESOLUTION ←────────── ANSWER_RECEIVED
```

Transitions are driven by GLib timers (for musical timing) and user input. Wrong answers don't end the round — the user can keep guessing until correct, and only the *first* attempt counts toward accuracy. (This matches Bemol's behavior and is gentler than a strict "one shot" quiz.)

---

## 4. UI Design

### Adaptive layout

Like Clicker, Tonic targets **phones and desktops with the same code path** using libadwaita's adaptive widgets:

- `AdwApplicationWindow` as the shell.
- `AdwNavigationView` for the practice → stats → preferences flow on phone.
- `AdwOverlaySplitView` on desktop, with a sidebar for navigation and the practice view as content.
- `AdwBreakpoint` to swap between the two at ~600px.

### Practice view (the screen the user spends 99% of time on)

Three vertical zones:

```
┌──────────────────────────────────┐
│  Key: C major          Level 2   │  ← header (current key + level)
├──────────────────────────────────┤
│                                  │
│         ▶ Replay cadence         │  ← top action
│                                  │
│         ♪    Listen…             │  ← state indicator (icon + label)
│                                  │
├──────────────────────────────────┤
│   ┌──────┐ ┌──────┐ ┌──────┐    │
│   │  do  │ │  re  │ │  mi  │    │  ← answer buttons
│   ├──────┤ ├──────┤ ├──────┤    │     (grid; sized for touch)
│   │  fa  │ │  sol │ │      │    │
│   └──────┘ └──────┘ └──────┘    │
├──────────────────────────────────┤
│  ✓ 18  ✗ 2     90%      Skip ⏭  │  ← footer (session stats + skip)
└──────────────────────────────────┘
```

- Answer buttons are at least 64×64dp (touch-target safe), arranged in a responsive grid that reflows from 4 columns on desktop to 3 on phone.
- The state indicator uses an icon + label combo (♪ "Listen…", ❓ "What did you hear?", ✓ "Correct — resolving…", ✗ "Try again").
- "Replay cadence" replays the establishing cadence without scoring it as a new attempt.
- "Skip" advances to a new note without scoring (for when audio glitches or the user lost focus).

### Visual feedback

- Correct answer: button briefly tints `success` accent, resolution plays.
- Wrong answer: button tints `error`, gently shakes (subtle, ~2px), other buttons remain active.
- No popup dialogs, no modal interruptions, no streak counters or gamification — the goal is calm, focused practice.

### Stats view

Simple AdwNavigationPage with:

- Accuracy line chart (last 30 days), via a small custom GTK drawing area or `cairo` directly. (Avoid adding a charting library dependency for one view.)
- Per-level accuracy bars.
- Total practice time.
- Current streak in days.

### Preferences

`AdwPreferencesWindow` with three pages:

- **Practice:** key (auto / C major / random), instrument (piano / guitar / strings / sine), tempo (60–120 bpm cadence speed), answer style (solfege / numbers).
- **Audio:** soundfont selection, output device override.
- **Data:** export session history as JSON, reset progress.

---

## 5. Data Model

### GSettings (preferences)

```
land.rob.tonic
  ├── current-level         (int, default 1)
  ├── current-key            (string, default "auto")
  ├── instrument            (string, default "piano")
  ├── cadence-tempo         (int, default 80)
  ├── answer-style          (string, default "solfege")
  ├── soundfont-path        (string, default "")
  └── window-size           (tuple)
```

### SQLite schema

```sql
CREATE TABLE sessions (
  id INTEGER PRIMARY KEY,
  started_at TEXT NOT NULL,    -- ISO 8601
  ended_at TEXT,
  level INTEGER NOT NULL,
  key TEXT NOT NULL,
  duration_seconds INTEGER
);

CREATE TABLE attempts (
  id INTEGER PRIMARY KEY,
  session_id INTEGER NOT NULL REFERENCES sessions(id),
  scale_degree INTEGER NOT NULL,   -- 0=tonic, 1=♭2, 2=2, ... 11=7
  user_answer INTEGER NOT NULL,
  correct INTEGER NOT NULL,        -- 0/1, first-attempt only
  attempts_count INTEGER NOT NULL, -- how many guesses before correct
  timestamp TEXT NOT NULL
);
```

This gives us per-degree accuracy analytics: the user might be 95% on `do/re/mi` but 60% on `ti`, and the UI can surface that.

---

## 6. Technical Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| FluidSynth latency on Linux Mobile | Pre-warm the synth on app launch; render notes ahead via offline buffer if needed. |
| SoundFont Flatpak bloat | Ship a stripped 15MB SF2; offer full download via in-app prompt. |
| PipeWire portal permissions on phone | Declare `--socket=pulseaudio` in Flatpak manifest; test on Phosh early. |
| Async timing (GLib + asyncio) | Reuse the `asyncio.set_event_loop()` pattern from Clicker. |
| Audio glitches when window loses focus | Use FluidSynth's own thread; do not gate audio on GTK main loop. |
| pyfluidsynth packaging in Flatpak | Use `flatpak_pip_generator` (note Clicker quirks: target `org.gnome.Sdk`, ignore post-completion crash). |

---

## 7. Roadmap

**v0.1 — Walking skeleton**
- Single hardcoded level (degrees 1–4 in C major).
- Cadence + note + resolution playing correctly.
- Solfege answer buttons working.
- No persistence, no stats.

**v0.2 — Levels and progression**
- All major-key levels 1–5 implemented.
- Auto-advance prompt at 90% accuracy.
- GSettings preferences.
- SQLite session storage.

**v0.3 — Polish and adaptive**
- Stats view with chart.
- Preferences window complete.
- Adaptive breakpoints tested on Phosh.
- Solfege ↔ scale-degree toggle.

**v0.4 — Minor keys and full chromatic**
- Minor-key cadences (i–iv–V–i).
- Chromatic levels.
- Random-key mode.

**v1.0 — Release**
- Flathub submission.
- Translated UI (at least en, es, fr, de).
- README, CONTRIBUTING, screenshots.
- Project page on Codeberg with Forgejo Actions for CI.

**Post-1.0 ideas (out of scope for v1)**
- Chord identification (extends the same engine: cadence → chord → answer).
- Custom soundfont gallery.
- Microphone-based singing-back exercises (would require pitch detection — significant scope).
- Practice reminders via background notifications.

---

## 8. Open Questions

1. **Should wrong answers play the resolution immediately, or only after the user gets it right?** Bemol does the latter; Benbassat's original does the former. The latter is more pedagogically rigorous but can frustrate beginners. **Tentative answer:** make it a preference, default to "after correct" (Bemol-style).

2. **Cadence voicing.** Block chords, arpeggiated, or piano comping pattern? **Tentative answer:** simple block chords for clarity; let advanced users pick arpeggiated in preferences later.

3. **Should we support custom level definitions?** Power users on r/musictheory will absolutely want to define their own progressions. **Tentative answer:** v1 ships with the curated progression; expose YAML-defined levels in v1.1.

4. **MPRIS integration?** Probably not — this is interactive practice, not media playback. Skip.

5. **What's the stopping condition for a "session"?** Bemol uses session = until you close the app. **Tentative answer:** match that. Each app open creates a session row; closing or 5-min idle ends it.

---

## 9. Naming and Branding

Working name *Tonic* is short, memorable, and musically literal (the tonic is the home note that the entire method orbits around). Alternatives if `Tonic` proves taken on Flathub:

- **Cadence** — also fitting; the cadence *is* the establishing event each round.
- **Solfa** — direct reference to the answer style.
- **Anchor** — what the tonic functionally is, less domain-jargony.

App icon concept: a stylized tuning fork in libadwaita accent color, or a single quarter note inside a soft-edged rounded square. Avoid skeuomorphic piano keys — that's the wrong instrument for an instrument-agnostic app.

---

## 10. Prior Art and Credits

- **Alain Benbassat** — original Functional Ear Trainer (Windows freeware) and the pedagogical method this app implements.
- **Bemol** (ftchirou/Bemol, MIT) — open-source iOS implementation; reference for level structure.
- **OpenEar** (ShacharHarshuv/open-ear, MIT) — Angular web app; reference for in-context exercise design.
- **LenMus Phonascus** (GPL-3) — broad music-learning app; reference for desktop-class scope.

---

*Document version: 0.1 — initial design*
