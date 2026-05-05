import os

from gi.repository import Adw, Gio, Gtk

from tonic import APP_NAME, VERSION
from tonic.practice_view import PracticeView
from tonic.progress.session import Session


_UI_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "ui")
)


@Gtk.Template(filename=os.path.join(_UI_DIR, "window.ui"))
class TonicWindow(Adw.ApplicationWindow):
    __gtype_name__ = "TonicWindow"

    window_title: Adw.WindowTitle = Gtk.Template.Child()
    content_box: Gtk.Box = Gtk.Template.Child()

    def __init__(self, application, session: Session, settings: Gio.Settings):
        super().__init__(application=application)
        self.session = session
        self.settings = settings
        self.set_title(APP_NAME)
        self.window_title.set_title(APP_NAME)

        about_action = Gio.SimpleAction.new("about", None)
        about_action.connect("activate", self._on_about)
        self.add_action(about_action)

        self.practice_view = PracticeView(session, settings)
        self.content_box.append(self.practice_view)

        self.connect("close-request", self._on_close)

    def _on_about(self, *_):
        about = Adw.AboutDialog(
            application_name=APP_NAME,
            application_icon="multimedia-audio-player",
            version=VERSION,
            license_type=Gtk.License.GPL_3_0,
            website="https://codeberg.org/robland/Tonic",
            issue_url="https://codeberg.org/robland/Tonic/issues",
            comments="Functional ear training using the Benbassat method.",
        )
        about.present(self)

    def _on_close(self, *_):
        self.session.shutdown()
        return False
