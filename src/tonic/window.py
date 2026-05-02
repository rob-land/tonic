from gi.repository import Adw, Gio, Gtk

from tonic.practice_view import PracticeView
from tonic.progress.session import Session


class TonicWindow(Adw.ApplicationWindow):
    def __init__(self, application, session: Session, settings: Gio.Settings):
        super().__init__(application=application)
        self.session = session
        self.settings = settings
        self.set_title("Tonic")
        self.set_default_size(480, 640)

        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        title = Adw.WindowTitle(title="Tonic", subtitle="Functional ear training")
        header.set_title_widget(title)
        toolbar.add_top_bar(header)

        self.practice_view = PracticeView(session, settings)
        toolbar.set_content(self.practice_view)

        self.set_content(toolbar)

        self.connect("close-request", self._on_close)

    def _on_close(self, *_):
        self.session.shutdown()
        return False
