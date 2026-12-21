import asyncio
import sys
import subprocess
from pathlib import Path
from rich.text import Text
from textual.widgets import Input, OptionList
from .sessions import accounts, active_profile, recent, launch
from textual.screen import ModalScreen
from textual.containers import Vertical
from .skins import ColorApp, SKINS, Skins, load_skin
from .library import Library
from .search import Messages
from .persistent import connect, daemon_path
from .terminals import Terminals
from .account_status import sign_in_status
from .controls import COMMANDS, commands, shortcuts

from textual import work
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


class Accounts(ModalScreen):
    BINDINGS = [("escape", "cancel", "Cancel"), ("ctrl+s", "check_sign_in", "Check sign-in")]
    HINT = "Enter Switch    Ctrl+S Check sign-in    Esc Cancel"
    CSS = """
    Accounts { align: center middle; }
    #accounts { width: 62; max-width: 96%; height: auto;
        background: $background; border: round $primary; padding: 1; }
    #accounts OptionList { height: auto; max-height: 10; border: none; }
    """

    def compose(self):
        roots = [(p.home / "projects").resolve() for p in self.profiles]
        with Vertical(id="accounts"):
            yield Static("[b]Accounts[/b]   /   Claude profiles")
            yield OptionList(*(Text(("● " if p == self.app.profile else "  ") +
                                    p.home.name + ("   (launcher)" if not p.explicit else "") +
                                    ("   • shared history" if roots.count(root) > 1 else ""))
                               for p, root in zip(self.profiles, roots)))
            yield Static(self.HINT, id="sign-in", markup=False)

    def on_mount(self):
        self.check = None
        options = self.query_one(OptionList)
        if self.app.profile in self.profiles:
            options.highlighted = self.profiles.index(self.app.profile)
        options.focus()

    def on_option_list_option_highlighted(self):
        if self.check is not None:
            self.check.cancel()
            self.check = None
        self.query_one("#sign-in", Static).update(self.HINT)

    def action_check_sign_in(self):
        index = self.query_one(OptionList).highlighted
        if index is not None and (self.check is None or self.check.is_finished):
            self.check = self.probe(index)

    @work(exclusive=True)
    async def probe(self, index):
        status = self.query_one("#sign-in", Static)
        status.update("Checking sign-in…")
        result = await asyncio.to_thread(sign_in_status, self.profiles[index])
        if self.is_mounted and self.query_one(OptionList).highlighted == index:
            status.update(f"{result}    Enter Switch    Esc Cancel")

    def on_option_list_option_selected(self, event):
        event.stop()
        self.dismiss(self.profiles[event.option_index])

    def action_cancel(self):
        self.dismiss()


class Picker(ColorApp):
    TITLE = "CDESK / Recent Claude sessions"
    BINDINGS = [("escape", "quit", "Close"), *COMMANDS]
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
        self.shortcuts = {}
        try:
            self.shortcuts = shortcuts()
            self.set_keymap(self.shortcuts)
        except (ValueError, OSError):
            self.notify("Check ~/.cdesk/shortcuts.toml. Using default shortcuts.", severity="warning")
        for skin in SKINS:
            self.register_theme(skin)
        self.theme = load_skin()
        self.index = {}
        self.scanning = False
        self.revision = 0
        self.profile = None
        self.new_chat = False
        self.terminal_action = None
        self.action_search()
        self.action_reload()
        self.set_interval(10, self.refresh_idle)

    def get_system_commands(self, screen):
        if not isinstance(screen, ModalScreen):
            yield from commands(self)
        yield from super().get_system_commands(screen)

    def action_trees(self):
        if not self.profile or isinstance(self.screen, ModalScreen):
            return
        from .trees import Trees

        def select(launch):
            if launch:
                self.open_workstation(launch)

        self.push_screen(Trees(Path.cwd()), select)

    def action_workstation(self):
        self.open_workstation()

    def open_workstation(self, launch=None):
        if not self.profile or isinstance(self.screen, ModalScreen):
            return
        exe = daemon_path()
        if not exe.is_file():
            self.notify("Run cargo build --locked -p cdesk-daemon to enable Workstation.", timeout=6)
            return
        try:
            from .workstation import Workstation
        except ModuleNotFoundError as error:
            if error.name != "pyte":
                raise
            self.notify("Update the client with .venv\\Scripts\\python -m pip install ./clients/textual",
                        severity="error", timeout=8)
            return
        screen = Workstation(exe, self.profile)
        if launch:
            screen.initial_tree = launch
        self.push_screen(screen)

    def idle_picker(self):
        return (self.profile is not None and not isinstance(self.screen, ModalScreen)
                and isinstance(self.focused, Input) and not self.focused.value)

    def refresh_idle(self):
        if not self.scanning and self.idle_picker():
            self.scanning = True
            self.scan_idle(self.profile, self.revision, self.index.copy())

    @work(group="history")
    async def scan_idle(self, profile, revision, cache):
        try:
            updated = await asyncio.to_thread(recent, profile.home / "projects", cache)
            if revision == self.revision and self.idle_picker() and profile == self.profile:
                self.index = cache
                if updated != self.sessions:
                    self.sessions = updated
                    self.filter_rows()
        finally:
            self.scanning = False

    def action_skins(self):
        if not isinstance(self.screen, ModalScreen):
            self.push_screen(Skins())

    def action_review(self):
        if isinstance(self.screen, ModalScreen):
            return
        index = self.query_one(OptionList).highlighted
        if index is None or index >= len(self.rows):
            self.notify("Select a session to review its workspace.")
            return
        from .review import Review
        self.push_screen(Review(self.rows[index].cwd))

    def action_studio(self):
        if not isinstance(self.screen, ModalScreen):
            from .studio_screen import Studio
            self.push_screen(Studio())

    def action_library(self):
        if self.profile and not isinstance(self.screen, ModalScreen):
            self.push_screen(Library())

    def action_messages(self):
        if self.profile and not isinstance(self.screen, ModalScreen):
            profile = self.profile

            def select(session):
                if session and self.profile == profile:
                    self.exit(session)

            self.push_screen(Messages(profile.home, self.query_one(Input).value), select)

    def action_flights(self):
        if isinstance(self.screen, ModalScreen):
            return
        from .flights import Flights

        def select(spec):
            if spec:
                self.terminal_action = ("record", spec)
                self.exit()

        self.push_screen(Flights(), select)

    def action_models(self):
        if isinstance(self.screen, ModalScreen):
            return
        from .models import Models

        def select(spec):
            if spec:
                self.terminal_action = ("model", spec)
                self.exit()

        self.push_screen(Models(), select)

    def action_terminals(self):
        if not self.profile or isinstance(self.screen, ModalScreen):
            return
        exe = daemon_path()
        if not exe.is_file():
            self.notify("Run cargo build --locked -p cdesk-daemon to enable Terminals.", timeout=6)
            return
        index = self.query_one(OptionList).highlighted
        session = self.rows[index] if index is not None and index < len(self.rows) else None

        def select(action):
            if action:
                self.terminal_action = action
                self.exit()

        self.push_screen(Terminals(exe, self.profile, session), select)

    def action_new(self):
        if self.profile and not isinstance(self.screen, ModalScreen):
            self.new_chat = True
            self.exit()

    def action_accounts(self):
        if isinstance(self.screen, ModalScreen):
            return
        screen = Accounts()
        try:
            screen.profiles = accounts()
        except OSError as error:
            self.notify(str(error), severity="error")
            return
        self.push_screen(screen, self.switch)

    def switch(self, profile):
        if profile is None or profile == self.profile:
            return
        self.profile = profile
        self.index.clear()
        self.query_one(Input).value = ""
        self.action_reload()
        self.action_search()

    def action_search(self):
        self.query_one(Input).focus()

    def action_reload(self):
        if isinstance(self.screen, ModalScreen):
            return
        self.revision += 1
        try:
            if not self.profile or not self.profile.explicit:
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
        if not isinstance(self.screen, ModalScreen):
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
        if isinstance(self.screen, ModalScreen):
            return
        if event.key == "down" and isinstance(self.focused, Input) and self.rows:
            event.stop()
            self.query_one(OptionList).focus()

    def on_input_submitted(self):
        if isinstance(self.screen, ModalScreen):
            return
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
    if picker.terminal_action:
        if picker.terminal_action[0] == "record":
            import sqlite3
            from .record_run import run_recorded
            try:
                sys.exit(run_recorded(picker.terminal_action[1], picker.profile))
            except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError) as error:
                sys.exit(f"Cannot record session: {error}")
        try:
            sys.exit(connect(daemon_path(), picker.terminal_action, picker.profile))
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            sys.exit(f"Cannot open terminal: {error}")
    if selected or picker.new_chat:
        try:
            sys.exit(launch(picker.profile, selected))
        except (OSError, ValueError) as error:
            sys.exit(f"Cannot launch Claude: {error}")


if __name__ == "__main__":
    main()
