# Tonic — Quick start

A functional ear-training app for GNOME desktop and Linux Mobile.
Teaches relative pitch via the Benbassat method: a cadence
establishes the key, a single note plays, you identify which
scale degree it is. Get it wrong? Keep guessing. Get it right?
Hear the note resolve to the tonic, then continue with the next.

This is a practice tool, not a game — the model is "10 minutes a
day for a few weeks" and you'll genuinely train your ear.

## Install

```bash
flatpak install --user rob-land land.rob.tonic
```

## First-time setup

No setup. Launch Tonic, hit **Start**. The first round begins.

Tonic ships with a bundled GeneralUser-GS soundfont (around
30 MB) so it works out of the box. If you have a system-wide
soundfont preference, set `TONIC_SOUNDFONT=/path/to/file.sf2`
and Tonic uses that instead.

## Daily use

### What you'll hear

Each round plays:

1. A **cadence** in C major (block chords: I → IV → V → I).
   Establishes the key in your ear.
2. A short **gap**.
3. A **single note** — one of the seven scale degrees of C major
   (excluding repeats from the previous round).

Tonic then waits for you to identify which scale degree the note
was.

### Answering

Seven buttons appear, one per scale degree:

- **1** (Do) — the tonic
- **2** (Re)
- **3** (Mi)
- **4** (Fa)
- **5** (Sol)
- **6** (La)
- **7** (Ti)

Tap the one you think matches. **First-attempt only** scoring:

- **Correct on first try** → counts as a win. You hear the note
  *resolve* to the tonic (the note slides up or down the scale
  back to 1), then the next round starts automatically.
- **Wrong on first try** → counts as a loss for the round. Keep
  guessing; the round only ends when you get it right. Resolution
  plays after the correct answer regardless.

This makes the score honestly reflect first-attempt accuracy
rather than rewarding stubborn guessing.

### Keyboard shortcuts

- **Space** — replay the cadence (useful if you weren't ready
  the first time).
- **S** — skip this round (counts as nothing).
- **Ctrl+Q** — quit.
- **1–7** number keys — direct answer entry (same as tapping).

## Levels

Tonic has five levels of difficulty. **Welcome screen → level
dropdown** picks which one to practice. Each level adds scale
degrees to the available set:

1. **Level 1** — 1, 3, 5 (tonic + 3rd + 5th — easiest, the most
   distinctive intervals)
2. **Level 2** — adds 2 (Re)
3. **Level 3** — adds 4 (Fa)
4. **Level 4** — adds 6 (La)
5. **Level 5** — all seven scale degrees

The level you're on is remembered across sessions
(GSettings → `current-level`).

### Advancing

Reach ≥90% accuracy across ≥10 rounds at your current level and
Tonic offers to advance you to the next. You can decline ("Keep
Practicing") and the prompt won't reappear for the current
session. The criterion is intentionally a soft suggestion — you
can stay at a level as long as you want.

## Progress tracking

Every round you play is recorded in a local SQLite progress
store: timestamp, level, target degree, your answer, attempt
count, correct/incorrect. The data exists; the dashboard view to
visualize it is roadmap (`stats_view` in the v0.3 plan).

For now: `~/.var/app/land.rob.tonic/data/tonic/progress.db` is a
plain SQLite file you can poke at with `sqlite3` or via:

```bash
flatpak run --command=python3 land.rob.tonic \
    /app/share/tonic/scripts/db_healthcheck.py
```

(That ships as part of the source tree; once published as a
standalone shipped script, the path will simplify.)

## Where things are kept

| What | Path |
| --- | --- |
| Current level / preferences | GSettings (`land.rob.tonic`) |
| Round-by-round progress | SQLite at `~/.var/app/land.rob.tonic/data/tonic/progress.db` |
| Soundfont (bundled) | `/app/share/soundfonts/GeneralUser-GS.sf2` |
| Logs | `~/.var/app/land.rob.tonic/data/tonic/tonic.log` |

## Notable limits

- **C major only**, today. The Benbassat method works in any
  key, and Tonic's audio module knows how to transpose, but the
  UI only exposes C. Roadmap: "Random key" mode that picks a
  different tonic per round.
- **Major scale only**, no minor / chromatic / modal. v0.4
  scope.
- **No solfege / numbers toggle** — the button labels are
  hard-coded to numbers (1-7). v0.3 scope.
- **No metronome / tempo control** — the cadence plays at a
  fixed 80 BPM. Tunable by editing `CADENCE_TEMPO_BPM` in
  `src/tonic/progress/session.py`, but no UI yet.
- **No stats view** — the progress.db has the data, the
  visualization hasn't been built.
- **No multi-instrument** — block-chord piano is the only voice.
  Tonic's synth module supports `guitar` / `strings` / `sine`
  via `INSTRUMENTS` constants but no UI picker.

## The pedagogy

The point of Tonic isn't to play games — it's to train relative
pitch. The Benbassat method (which Tonic implements) is built on
a few principles:

- **Key context first.** A cadence establishes the tonal center
  before the test note. Without it you'd be testing absolute
  pitch (a much rarer skill).
- **Hear the function, not the interval.** Sol *as the dominant*
  feels different from Fa *as the subdominant*. The brain
  pattern-matches function to ear over time.
- **Resolution after every correct answer.** Hearing the note
  pull back to the tonic reinforces the function-tagging.
- **Block-chord cadence, not arpeggio.** Arpeggios accidentally
  prime you to hear the answer; blocks just establish the key
  without leaking information.

Ten minutes a day for a few weeks and you'll start naming
degrees without thinking. Skip to Level 5 too fast and you'll
just be guessing; the level progression exists for a reason.
