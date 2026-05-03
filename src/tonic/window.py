from gi.repository import Adw, Gio, Gtk

from tonic import APP_NAME, VERSION
from tonic.practice_view import PracticeView
from tonic.progress.session import Session


class TonicWindow(Adw.ApplicationWindow):
    def __init__(self, application, session: Session, settings: Gio.Settings):
        super().__init__(application=application)
        self.session = session
        self.settings = settings
        self.set_title(APP_NAME)
        self.set_default_size(480, 640)

        about_action = Gio.SimpleAction.new("about", None)
        about_action.connect("activate", self._on_about)
        self.add_action(about_action)

        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        header.set_title_widget(Adw.WindowTitle(title=APP_NAME))

        menu = Gio.Menu()
        menu.append(f"About {APP_NAME}", "win.about")
        menu_button = Gtk.MenuButton(
            icon_name="open-menu-symbolic",
            menu_model=menu,
            primary=True,
            tooltip_text="Main Menu",
        )
        header.pack_end(menu_button)

        toolbar.add_top_bar(header)

        self.practice_view = PracticeView(session, settings)
        toolbar.set_content(self.practice_view)

        self.set_content(toolbar)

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
