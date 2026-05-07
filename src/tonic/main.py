import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio  # noqa: E402

from tonic.const import APP_ID  # noqa: E402
from tonic.audio.synth import Synth  # noqa: E402
from tonic.progress.session import Session  # noqa: E402
from tonic.progress.store import Store  # noqa: E402
from tonic.window import TonicWindow  # noqa: E402


PRACTICE_KEY = "C major"


class TonicApplication(Adw.Application):
    def __init__(self):
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self.synth: Synth | None = None
        self.session: Session | None = None
        self.store: Store | None = None
        self.session_id: int | None = None

        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_: self.quit())
        self.add_action(quit_action)
        self.set_accels_for_action("app.quit", ["<Control>q"])

    def do_activate(self):
        if self.synth is None:
            self.synth = Synth()
            self.synth.start()
        if self.store is None:
            self.store = Store()
        settings = Gio.Settings.new(APP_ID)
        if self.session is None:
            level = settings.get_int("current-level")
            self.session = Session(self.synth, level_number=level)
            self.session_id = self.store.start_session(level, PRACTICE_KEY)
            self.session.connect("round-complete", self._on_round_complete)
            self.session.connect("level-changed", self._on_level_changed)

        win = self.props.active_window
        if win is None:
            win = TonicWindow(self, self.session, settings)
        win.present()

    def _on_round_complete(self, _session, scale_degree, user_answer, correct, attempts_count):
        if self.store is None or self.session_id is None:
            return
        self.store.record_attempt(
            self.session_id, scale_degree, user_answer, bool(correct), attempts_count
        )

    def _on_level_changed(self, _session, new_level: int) -> None:
        if self.store is None:
            return
        if self.session_id is not None:
            self.store.end_session(self.session_id)
        self.session_id = self.store.start_session(new_level, PRACTICE_KEY)

    def do_shutdown(self):
        if self.store is not None and self.session_id is not None:
            self.store.end_session(self.session_id)
            self.session_id = None
        if self.session is not None:
            self.session.shutdown()
        if self.store is not None:
            self.store.close()
        if self.synth is not None:
            self.synth.close()
        Adw.Application.do_shutdown(self)


def main(argv=None):
    app = TonicApplication()
    return app.run(argv if argv is not None else sys.argv)


if __name__ == "__main__":
    sys.exit(main())
