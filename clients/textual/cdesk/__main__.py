import sys
from rich.text import Text
from textual.widgets import Input, OptionList
from .sessions import active_profile, recent, resume
from .skins import SKINS, Skins, load_skin

from textual.app import App
from textual.widgets import Footer, Header, Static


class WorkspaceView(App):
    TITLE = "CDESK / Workspace checks"
    BINDINGS = [("q", "quit", "Quit")]
    CSS = """
    Screen { background: #24283b; }
    #roots { border: round #7aa2f7; margin: 1 2; padding: 1; color: #9ece6a; }
    """

    def __init__(self, report):
        super().__init__()
        self.report = report

    def compose(self):
        yield Header()
        yield Static(self.report, markup=False, id="roots")
        yield Footer()


class Picker(App):
    TITLE = "CDESK / Recent Claude sessions"
    BINDINGS = [("escape", "quit", "Close"), ("f5", "reload", "Refresh"),
                ("ctrl+f", "search", "Search"), ("f2", "skins", "Skins")]
    CSS = """
    Input { margin: 0 1; border: tall $primary; }
    OptionList { margin: 0 1; background: $background; }
    Static { margin: 0 2; color: $foreground; }
    """

    def compose(self):
        yield Header()
        yield Input(placeholder="Filter by project or prompt")
        yield Static(markup=False)
        yield OptionList()
        yield Footer()

    def on_mount(self):
        for skin in SKINS:
            self.register_theme(skin)
        self.theme = load_skin()
        self.index = {}
        self.action_search()
        self.action_reload()
        self.set_interval(10, self.refresh_idle)

    def refresh_idle(self):
        # Keep the target of Enter stable during a search or list navigation.
        if isinstance(self.focused, Input) and not self.focused.value and self.profile:
            updated = recent(self.profile.home / "projects", self.index)
            if updated != self.sessions:
                self.sessions = updated
                self.filter_rows()

    def action_skins(self):
        if not isinstance(self.screen, Skins):
            self.push_screen(Skins())

    def action_search(self):
        self.query_one(Input).focus()

    def action_reload(self):
        try:
            self.profile = active_profile()
        except OSError as error:
            self.sessions = []
            self.rows = []
            self.profile = None
            self.query_one(OptionList).clear_options()
            self.query_one(Static).update(f"Cannot read Claude launcher: {error}. F5 retries.")
            return
        self.sub_title = self.profile.home.name
        self.sessions = recent(self.profile.home / "projects", self.index)
        self.filter_rows()

    def on_input_changed(self):
        self.filter_rows()

    def filter_rows(self):
        if self.profile is None:
            return
        query = self.query_one(Input).value.strip().casefold()
        self.rows = [s for s in self.sessions if query in f"{s.cwd} {s.title}".casefold()]
        options = self.query_one(OptionList)
        options.clear_options()
        for s in self.rows:
            label = Text(s.title, style="bold")
            label.append(f"\n{s.cwd}  ·  {s.id[:8]}", style="dim")
            options.add_option(label)
        if self.rows:
            options.highlighted = 0
            status = f"{len(self.rows)} sessions   ↓ Browse   Enter Resume"
        elif self.sessions:
            status = "No matches. Try a shorter search."
        else:
            status = f"No sessions found in {self.profile.home / 'projects'}. Start a Claude chat, then press F5."
        self.query_one(Static).update(status)

    def on_key(self, event):
        if event.key == "down" and isinstance(self.focused, Input) and self.rows:
            event.stop()
            self.query_one(OptionList).focus()

    def on_input_submitted(self):
        self.filter_rows()
        if self.rows:
            self.exit(self.rows[0])

    def on_option_list_option_selected(self, event):
        self.exit(self.rows[event.option_index])


def main():
    if len(sys.argv) > 1:
        WorkspaceView("\n".join(sys.argv[1:])).run()
        return
    picker = Picker()
    selected = picker.run()
    if selected:
        try:
            sys.exit(resume(selected, picker.profile))
        except (OSError, ValueError) as error:
            sys.exit(f"Cannot resume: {error}")


if __name__ == "__main__":
    main()
