"""Stats dialog — surfaces the data we've been writing to progress.db.

Built programmatically (no .blp template) because every row is
data-driven: per-degree, per-level, per-day groups vary with what
the user has actually practised. Keeping it in code lets the page
collapse cleanly when the store is empty rather than carrying a
bunch of `visible: <expr>` Blueprint scaffolding.

Solfege labels are hard-coded to numbers + Western syllables to
match the practice buttons; if the future "solfege / numbers
toggle" lands we should read from the same source the practice
page uses.
"""
from __future__ import annotations

from gi.repository import Adw, Gtk

from tonic.progress.store import Store


_DEGREE_NAMES = {
    1: "Do",
    2: "Re",
    3: "Mi",
    4: "Fa",
    5: "Sol",
    6: "La",
    7: "Ti",
}


def _format_duration(seconds: int) -> str:
    """Compact, human-readable duration. Avoids 0h 0m 12s clutter."""
    if seconds <= 0:
        return "0s"
    hours, rem = divmod(seconds, 3600)
    mins, secs = divmod(rem, 60)
    parts: list[str] = []
    if hours:
        parts.append(f"{hours}h")
    if mins:
        parts.append(f"{mins}m")
    if secs and not hours:
        parts.append(f"{secs}s")
    return " ".join(parts) or "0s"


class StatsDialog(Adw.Dialog):
    __gtype_name__ = "TonicStatsDialog"

    def __init__(self, store: Store) -> None:
        super().__init__(title="Practice Stats")
        self.set_content_width(420)
        self.set_content_height(640)

        toolbar = Adw.ToolbarView()
        toolbar.add_top_bar(Adw.HeaderBar())
        self.set_child(toolbar)

        page = Adw.PreferencesPage()
        toolbar.set_content(page)

        self._populate(page, store)

    def _populate(self, page: Adw.PreferencesPage, store: Store) -> None:
        overall = store.overall_stats()
        if not overall["rounds"]:
            empty = Adw.StatusPage(
                icon_name="emblem-default-symbolic",
                title="No practice data yet",
                description="Finish a round or two and your stats will appear here.",
            )
            page.add(self._wrap_status(empty))
            return

        # --- summary ----------------------------------------------------
        summary = Adw.PreferencesGroup()
        summary.set_title("Overall")
        summary.add(self._row("Rounds played",     f"{overall['rounds']:,}"))
        summary.add(self._row("First-attempt accuracy",
                              f"{overall['accuracy']:.0f}%"))
        summary.add(self._row("Time practising",
                              _format_duration(overall["seconds"])))
        summary.add(self._row("Sessions",          f"{overall['sessions']:,}"))
        page.add(summary)

        # --- by scale degree -------------------------------------------
        degrees = store.by_degree()
        if degrees:
            grp = Adw.PreferencesGroup()
            grp.set_title("By scale degree")
            grp.set_description("First-attempt accuracy on each note of the scale.")
            for entry in degrees:
                d = entry["degree"]
                label = f"{d} ({_DEGREE_NAMES.get(d, '?')})"
                subtitle = (
                    f"{entry['correct']:,} / {entry['first']:,}"
                    if entry["first"]
                    else "No first-attempt rounds yet"
                )
                row = Adw.ActionRow(title=label, subtitle=subtitle)
                pct = entry["accuracy"]
                row.add_suffix(Gtk.Label(label=f"{pct:.0f}%", css_classes=["title-3"]))
                grp.add(row)
            page.add(grp)

        # --- by level --------------------------------------------------
        levels = [l for l in store.by_level() if l["rounds"]]
        if levels:
            grp = Adw.PreferencesGroup()
            grp.set_title("By level")
            for entry in levels:
                row = Adw.ActionRow(
                    title=f"Level {entry['level']}",
                    subtitle=f"{entry['rounds']:,} rounds",
                )
                row.add_suffix(Gtk.Label(
                    label=f"{entry['accuracy']:.0f}%",
                    css_classes=["title-3"],
                ))
                grp.add(row)
            page.add(grp)

        # --- daily (last 7 days) ---------------------------------------
        daily = store.daily(7)
        if daily:
            grp = Adw.PreferencesGroup()
            grp.set_title("Last 7 days")
            grp.set_description("Per-day rounds and first-attempt accuracy.")
            for entry in daily:
                row = Adw.ActionRow(
                    title=entry["day"],
                    subtitle=f"{entry['rounds']:,} rounds",
                )
                row.add_suffix(Gtk.Label(
                    label=f"{entry['accuracy']:.0f}%",
                    css_classes=["title-3"],
                ))
                grp.add(row)
            page.add(grp)

    def _row(self, title: str, value: str) -> Adw.ActionRow:
        row = Adw.ActionRow(title=title)
        row.add_suffix(Gtk.Label(label=value, css_classes=["title-3"]))
        return row

    def _wrap_status(self, status: Adw.StatusPage) -> Adw.PreferencesGroup:
        # Adw.PreferencesPage only accepts PreferencesGroup children, so
        # wrap the empty-state in a borderless group.
        grp = Adw.PreferencesGroup()
        grp.add(status)
        return grp
