import os

import fluidsynth

DEFAULT_SOUNDFONT_CANDIDATES = (
    "/app/share/soundfonts/GeneralUser-GS.sf2",
    "/usr/share/soundfonts/GeneralUser-GS.sf2",
    "/usr/share/soundfonts/FluidR3_GM.sf2",
    "/usr/share/soundfonts/default.sf2",
    "/usr/share/sounds/sf2/default.sf2",
    "/usr/share/sounds/sf2/default-GM.sf2",
    "/usr/share/sounds/sf2/FluidR3_GM.sf2",
    "/usr/share/sounds/sf2/TimGM6mb.sf2",
)

INSTRUMENTS = {
    "piano": (0, 0),
    "guitar": (0, 24),
    "strings": (0, 48),
    "sine": (0, 80),
}


def find_soundfont() -> str | None:
    env = os.environ.get("TONIC_SOUNDFONT")
    if env and os.path.isfile(env):
        return env
    for path in DEFAULT_SOUNDFONT_CANDIDATES:
        if os.path.isfile(path):
            return path
    return None


class Synth:
    def __init__(self, soundfont_path: str | None = None, instrument: str = "piano"):
        self.soundfont_path = soundfont_path or find_soundfont()
        if self.soundfont_path is None:
            raise FileNotFoundError(
                "no GM soundfont found; install fluid-soundfont-gm or set TONIC_SOUNDFONT"
            )
        self.instrument = instrument
        self._fs: fluidsynth.Synth | None = None
        self._sfid: int | None = None

    def start(self) -> None:
        fs = fluidsynth.Synth()
        fs.start()
        sfid = fs.sfload(self.soundfont_path)
        bank, preset = INSTRUMENTS.get(self.instrument, INSTRUMENTS["piano"])
        fs.program_select(0, sfid, bank, preset)
        self._fs = fs
        self._sfid = sfid

    def note_on(self, midi: int, velocity: int = 80) -> None:
        if self._fs is not None:
            self._fs.noteon(0, midi, velocity)

    def note_off(self, midi: int) -> None:
        if self._fs is not None:
            self._fs.noteoff(0, midi)

    def chord_on(self, notes, velocity: int = 70) -> None:
        for n in notes:
            self.note_on(n, velocity)

    def chord_off(self, notes) -> None:
        for n in notes:
            self.note_off(n)

    def all_off(self) -> None:
        if self._fs is not None:
            for n in range(128):
                self._fs.noteoff(0, n)

    def close(self) -> None:
        if self._fs is not None:
            self.all_off()
            self._fs.delete()
            self._fs = None
