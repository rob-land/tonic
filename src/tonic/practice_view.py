from gi.repository import Adw, Gio, GLib, Gtk

from tonic.audio import theory
from tonic.audio.exercises import LEVELS, get_level
from tonic.progress.session import Session


STATE_LABELS = {
    "IDLE": ("media-playback-start-symbolic", "Ready"),
    "PLAYING_CADENCE": ("audio-x-generic-symbolic", "Establishing key…"),
    "PLAYING_NOTE": ("audio-volume-high-symbolic", "Listen…"),
    "AWAITING_ANSWER": ("dialog-question-symbolic", "What did you hear?"),
    "PLAYING_RESOLUTION": ("object-select-symbolic", "Resolving…"),
}


class PracticeView(Gtk.Box):
    def __init__(self, session: Session, settings: Gio.Settings):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.session = session
        self.settings = settings
        self._answer_buttons: dict[int, Gtk.Button] = {}
        self._feedback_clear_id: int | None = None

        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_vexpand(True)
        self.stack.set_hexpand(True)
        self.stack.add_named(self._build_welcome(), "welcome")
        self.stack.add_named(self._build_practice(), "practice")
        self.stack.set_visible_child_name("welcome")
        self.append(self.stack)

        session.connect("state-changed", self._on_state_changed)
        session.connect("answer-result", self._on_answer_result)
        session.connect("score-changed", self._on_score_changed)
        session.connect("round-ready", self._on_round_ready)
        session.connect("advance-suggested", self._on_advance_suggested)

        self._update_buttons_sensitive(False)
        self._update_state_indicator("IDLE")

    def _build_welcome(self) -> Gtk.Widget:
        page = Adw.StatusPage(
            icon_name="multimedia-audio-player",
            title="Functional Ear Training",
            description="Identify the note within an established key.",
        )

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        body.set_halign(Gtk.Align.CENTER)

        labels = [f"Level {lvl.number}: {lvl.name}" for lvl in LEVELS]
        self.level_dropdown = Gtk.DropDown.new_from_strings(labels)
        self.level_dropdown.set_selected(self._level_index(self.session.level.number))

        start = Gtk.Button(label="Start")
        start.add_css_class("suggested-action")
        start.add_css_class("pill")
        start.set_halign(Gtk.Align.CENTER)
        start.connect("clicked", self._on_welcome_start)

        body.append(self.level_dropdown)
        body.append(start)
        page.set_child(body)
        return page

    @staticmethod
    def _level_index(number: int) -> int:
        for i, lvl in enumerate(LEVELS):
            if lvl.number == number:
                return i
        return 0

    def _build_practice(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        box.set_margin_top(12)
        box.set_margin_bottom(12)
        box.set_margin_start(12)
        box.set_margin_end(12)
        box.append(self._build_top())
        box.append(self._build_state_indicator())
        box.append(self._build_answer_grid())
        box.append(Gtk.Box(vexpand=True))
        box.append(self._build_footer())

        controller = Gtk.ShortcutController()
        controller.set_scope(Gtk.ShortcutScope.LOCAL)
        controller.add_shortcut(self._make_shortcut("space", self._shortcut_replay))
        controller.add_shortcut(self._make_shortcut("s", self._shortcut_skip))
        box.add_controller(controller)
        return box

    @staticmethod
    def _make_shortcut(trigger_str: str, callback) -> Gtk.Shortcut:
        return Gtk.Shortcut.new(
            Gtk.ShortcutTrigger.parse_string(trigger_str),
            Gtk.CallbackAction.new(callback),
        )

    def _shortcut_replay(self, *_) -> bool:
        self.session.replay_cadence()
        return True

    def _shortcut_skip(self, *_) -> bool:
        self.session.skip()
        return True

    def _on_welcome_start(self, _button) -> None:
        chosen = LEVELS[self.level_dropdown.get_selected()]
        self._apply_level(chosen.number)
        self.stack.set_visible_child_name("practice")
        self.session.start_round()

    def _apply_level(self, number: int) -> None:
        lvl = get_level(number)
        if number != self.session.level.number:
            self.session.set_level(number)
            self._populate_answer_grid()
        self.settings.set_int("current-level", number)
        self.level_label.set_text(f"Level {lvl.number}: {lvl.name}")
        self.level_dropdown.set_selected(self._level_index(number))

    def _build_top(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        box.set_margin_bottom(12)

        self.key_label = Gtk.Label(xalign=0)
        self.key_label.add_css_class("title-3")
        self.key_label.set_text(f"Key: C major")

        self.level_label = Gtk.Label(xalign=1)
        self.level_label.add_css_class("dim-label")
        self.level_label.set_text(f"Level {self.session.level.number}: {self.session.level.name}")

        self.replay_button = Gtk.Button(label="Replay cadence")
        self.replay_button.set_icon_name("media-playlist-repeat-symbolic")
        self.replay_button.add_css_class("flat")
        self.replay_button.connect("clicked", lambda *_: self.session.replay_cadence())

        box.append(self.key_label)
        box.append(Gtk.Box(hexpand=True))
        box.append(self.replay_button)
        box.append(self.level_label)
        return box

    def _build_state_indicator(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_margin_top(24)
        box.set_margin_bottom(24)
        box.set_halign(Gtk.Align.CENTER)

        self.state_icon = Gtk.Image.new_from_icon_name("media-playback-start-symbolic")
        self.state_icon.set_pixel_size(48)
        self.state_label = Gtk.Label(label="Ready")
        self.state_label.add_css_class("title-2")

        box.append(self.state_icon)
        box.append(self.state_label)
        return box

    def _build_answer_grid(self) -> Gtk.Widget:
        flow = Gtk.FlowBox()
        flow.set_selection_mode(Gtk.SelectionMode.NONE)
        flow.set_homogeneous(True)
        flow.set_min_children_per_line(3)
        flow.set_max_children_per_line(4)
        flow.set_row_spacing(8)
        flow.set_column_spacing(8)
        self._answer_grid = flow
        self._populate_answer_grid()
        return flow

    def _populate_answer_grid(self) -> None:
        child = self._answer_grid.get_first_child()
        while child is not None:
            self._answer_grid.remove(child)
            child = self._answer_grid.get_first_child()
        self._answer_buttons.clear()

        for degree in self.session.level.degrees:
            label = theory.label_for_degree(degree)
            button = Gtk.Button(label=label)
            button.set_size_request(80, 80)
            button.add_css_class("pill")
            button.add_css_class("title-2")
            button.connect("clicked", self._on_answer_clicked, degree)
            self._answer_buttons[degree] = button
            self._answer_grid.append(button)
        self._update_buttons_sensitive(self.session.state == "AWAITING_ANSWER")

    def _build_footer(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        box.set_margin_top(12)

        self.correct_label = Gtk.Label(label="✓ 0")
        self.correct_label.add_css_class("success")
        self.incorrect_label = Gtk.Label(label="✗ 0")
        self.incorrect_label.add_css_class("error")
        self.accuracy_label = Gtk.Label(label="—")
        self.accuracy_label.add_css_class("dim-label")

        self.skip_button = Gtk.Button(label="Skip")
        self.skip_button.set_icon_name("media-skip-forward-symbolic")
        self.skip_button.add_css_class("flat")
        self.skip_button.connect("clicked", lambda *_: self.session.skip())

        box.append(self.correct_label)
        box.append(self.incorrect_label)
        box.append(Gtk.Box(hexpand=True))
        box.append(self.accuracy_label)
        box.append(Gtk.Box(hexpand=True))
        box.append(self.skip_button)
        return box

    def _on_answer_clicked(self, _button: Gtk.Button, degree: int) -> None:
        self.session.submit_answer(degree)

    def _on_state_changed(self, _session, state: str) -> None:
        self._update_state_indicator(state)
        self._update_buttons_sensitive(state == "AWAITING_ANSWER")

    def _update_state_indicator(self, state: str) -> None:
        icon, text = STATE_LABELS.get(state, ("", ""))
        self.state_icon.set_from_icon_name(icon)
        self.state_label.set_text(text)

    def _update_buttons_sensitive(self, sensitive: bool) -> None:
        for b in self._answer_buttons.values():
            b.set_sensitive(sensitive)

    def _on_answer_result(self, _session, correct: bool, correct_degree: int, answer_degree: int) -> None:
        button = self._answer_buttons.get(answer_degree)
        if button is None:
            return
        css_class = "suggested-action" if correct else "destructive-action"
        button.add_css_class(css_class)
        if correct:
            self.state_label.set_text("Correct")
        else:
            self.state_label.set_text("Try again")
        self._schedule_feedback_clear(button, css_class)

    def _schedule_feedback_clear(self, button: Gtk.Button, css_class: str) -> None:
        def clear():
            button.remove_css_class(css_class)
            return False
        GLib.timeout_add(700, clear)

    def _on_score_changed(self, _session, correct: int, incorrect: int) -> None:
        self.correct_label.set_text(f"✓ {correct}")
        self.incorrect_label.set_text(f"✗ {incorrect}")
        total = correct + incorrect
        self.accuracy_label.set_text(f"{round(100 * correct / total)}%" if total else "—")

    def _on_round_ready(self, _session) -> None:
        GLib.timeout_add(400, self._auto_next_round)

    def _on_advance_suggested(self, _session, next_level: int) -> None:
        nxt = get_level(next_level)
        accuracy = self.accuracy_label.get_text()
        dialog = Adw.AlertDialog(
            heading="Ready for the next level?",
            body=(
                f"You're at {accuracy} on Level {self.session.level.number}. "
                f"Try Level {next_level}: {nxt.name}?"
            ),
        )
        dialog.add_response("stay", "Keep Practicing")
        dialog.add_response("advance", "Advance")
        dialog.set_response_appearance("advance", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("advance")
        dialog.set_close_response("stay")
        dialog.connect("response", self._on_advance_response, next_level)
        dialog.present(self.get_root())

    def _on_advance_response(self, _dialog, response: str, next_level: int) -> None:
        if response == "advance":
            self._apply_level(next_level)
        self.session.start_round()

    def _auto_next_round(self) -> bool:
        self.session.start_round()
        return False
