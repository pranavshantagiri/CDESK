from collections import Counter
import asyncio
import os
import sys
import subprocess
from pathlib import Path
from rich.text import Text
from textual.widgets import Button, Input, OptionList
from .sessions import require_workspace, accounts, active_profile, recent, launch, shared_histories
from textual.screen import ModalScreen
from textual.containers import Horizontal, Vertical
from .motion import FRAMES, Matches, Welcome, particles, reveal
from .scenery import artwork, signature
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
        self.shared = shared_histories(self.profiles)
        self.results = {}
        with Vertical(id="accounts"):
            yield Static("[b]Accounts[/b]   /   Claude profiles")
            yield OptionList(*(self.label(p) for p in self.profiles))
            yield Static(self.HINT, id="sign-in", markup=False)

    def label(self, profile):
        row = Text(("\u25cf " if profile == self.app.profile else "  ") + profile.home.name)
        if not profile.explicit:
            row.append(" (launcher)", style="dim")
        if profile.home in self.shared:
            row.append("  shared history", style="bold")
        if profile in self.results:
            row.append("  " + self.results[profile])
        return row

    def on_mount(self):
        reveal(self.query_one("#accounts"))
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
            profile = self.profiles[index]
            self.results[profile] = result
            self.query_one(OptionList).replace_option_prompt_at_index(index, self.label(profile))
            status.update(f"{result}    Enter Switch    Esc Cancel")

    def on_option_list_option_selected(self, event):
        event.stop()
        self.dismiss(self.profiles[event.option_index])

    def action_cancel(self):
        self.dismiss()


class Picker(ColorApp):
    TITLE = "CDESK"
    BINDINGS = [("escape", "quit", "Close"), *COMMANDS,
                ("alt+h", "header", "Project bar"), ("alt+i", "info", "Details"),
                ("alt+m", "agent_menu", "Agent and model"), ("alt+p", "providers", "All providers"),
                ("alt+1", "folder", "Open folder"), ("alt+2", "recent", "Recent projects"),
                ("alt+3", "github", "GitHub"), ("alt+d", "project", "Project"), ("alt+c", "codex", "Codex"), ("alt+o", "opencode", "OpenCode")]
    CSS = """
    #home { background: $background; height: 1fr; padding: 0 2; align-horizontal: center; }
    #home .gutter { width: 1fr; min-width: 0; height: 1fr; }
    #home #body { width: 100%; max-width: 96; padding-top: 1; }
    #home Static { height: auto; color: $foreground; }
    #home #entries { height: 1; margin-bottom: 1; }
    #home #entries Button { width: 1fr; height: 1; min-width: 1; border: none; padding: 0;
        background: $background; color: $text-muted; text-style: none; }
    #home #entries Button:hover, #home #entries Button:focus { color: $primary; text-style: underline; }
    #home #location { color: $text-muted; height: 1; }
    #home #brand { width: auto; padding-right: 2; }
    #home #identity { height: 1; margin-bottom: 1; }
    #home #filter { height: 3; padding: 0 1; border: none; background: $surface; }
    #home #filter Input { width: 1fr; height: 1; margin: 1 0; padding: 0; background: $surface; border: none; }
    #home #filter #caret { width: 3; color: $primary; margin: 1 0; text-style: bold; }
    #home #scope { margin: 1 0; color: $text-muted; }
    #home #results { height: 1fr; }
    #home #welcome { width: 1fr; height: 1fr; }
    #home #detail { display: none; }
    #home.wide.details #detail { display: block; width: 31%; padding: 0 1 0 2; }
    #home #detail-title { color: $primary; text-style: bold; }
    #home #detail-path { color: $text-muted; margin: 1 0; max-height: 4; }
    #home #detail-hint { color: $foreground; }
    #home OptionList { width: 1fr; height: 1fr; background: $background; border: none; padding: 0; }
    #home OptionList > .option-list--option { padding: 0 1; }
    #home OptionList > .option-list--option-highlighted {
        background: $primary 13%; color: $foreground; }
    #home #primary { color: $primary; }
    #home #sections { color: $text-muted; margin-bottom: 1; }
    #home.small #entries, #home.small #scope, #home.small #sections, #home.small #identity { margin: 0; }
    #home.small #body { padding-top: 0; }
    #home.small #filter { height: 1; }
    #home.small #filter Input, #home.small #filter #caret { margin: 0; }
    """

    def compose(self):
        with Horizontal(id="home"):
            yield Welcome(classes="gutter")
            with Vertical(id="body"):
                with Horizontal(id="entries"):
                    yield Button("Open folder", id="folder")
                    yield Button("Recent projects", id="recent")
                    yield Button("GitHub", id="github")
                with Horizontal(id="identity"):
                    yield Static(id="brand")
                    yield Static(id="location")
                with Horizontal(id="filter"):
                    yield Static(" >", id="caret")
                    yield Input(placeholder="Find a project, chat or model")
                yield Static(markup=False, id="scope")
                with Horizontal(id="results"):
                    yield Matches()
                    yield Welcome(id="welcome")
                    with Vertical(id="detail"):
                        yield Static(id="detail-title", markup=False)
                        yield Static(id="detail-path", markup=False)
                        yield Static(id="detail-hint", markup=False)
                yield Static(id="primary")
                yield Static(id="sections")
            yield Welcome(classes="gutter")

    def on_resize(self, event):
        if self.query("#home"):
            self.draw_home(event.size)
            if hasattr(self, "shortcuts"):
                self.navigation(event.size.width)

    def action_header(self):
        if not isinstance(self.screen, ModalScreen):
            bar = self.query_one("#entries")
            bar.display = not bar.display
            self.navigation()
            self.action_search()

    def action_info(self):
        if not isinstance(self.screen, ModalScreen):
            if self.size.width < 80:
                self.notify("Widen the window to 80 columns for project details.")
                return
            self.query_one("#home").toggle_class("details")
            self.navigation()

    def draw_home(self, size=None):
        if self.query("#home"):
            size = size or self.size
            home = self.query_one("#home")
            home.set_class(size.height < 22, "small")
            home.set_class(size.width >= 80, "wide")
            home.query_one("#brand", Static).update(signature(self.theme))
            home.query_one("#location", Static).update(Text(str(Path.cwd()), no_wrap=True, overflow="ellipsis"))
            for number, (key, title, short) in enumerate([
                ("folder", "Open folder", "Folder"), ("recent", "Recent projects", "Recent"),
                ("github", "GitHub repo", "GitHub")], 1):
                label = short if size.width < 72 else title
                if size.width >= 48:
                    label += f"  Alt+{number}"
                home.query_one("#" + key, Button).label = label

    def on_option_list_option_highlighted(self, event):
        if not isinstance(self.screen, ModalScreen) and event.option_index < len(self.rows):
            self.preview(self.rows[event.option_index])

    def preview(self, session):
        if session:
            name = session.cwd.name or str(session.cwd)
            path = str(session.cwd)
            count = sum(s.cwd == session.cwd for s in self.sessions)
            hint = (f"{count} recent chat" + ("s" if count != 1 else "") +
                    "\n\nAlt+D   This project\nEnter    Resume selected")
        else:
            name = "Start here"
            path = "Choose a client in Models or start a local shell."
            hint = "Open Accounts to browse clients and check sign-in."
        self.query_one("#detail-title", Static).update(name)
        self.query_one("#detail-path", Static).update(path)
        self.query_one("#detail-hint", Static).update(hint)

    def action_folder(self):
        self.choose_project("folder")

    def action_recent(self):
        self.choose_project("recent")

    def action_github(self):
        self.choose_project("github")

    def on_button_pressed(self, event):
        if event.button.id in ("folder", "recent", "github"):
            self.choose_project(event.button.id)

    def choose_project(self, mode):
        if isinstance(self.screen, ModalScreen):
            return
        from .projects import Projects, remember

        def opened(path):
            if path is None:
                self.action_search()
                return
            try:
                os.chdir(path)
            except (ValueError, OSError):
                self.notify("Cannot open that folder. Check the path and permissions.", severity="error")
                return
            folder = Path.cwd()
            try:
                remember(folder)
            except OSError:
                self.notify("Folder open. Could not save recent projects.", severity="warning")
            self.query_one("#entries").display = False
            self.draw_home()
            self.animate_mark()
            self.navigation()
            self.project = folder
            self.query_one(Input).value = ""
            self.filter_rows()
            self.action_search()

        self.push_screen(Projects(mode, self.sessions), opened)

    def action_project(self):
        if isinstance(self.screen, ModalScreen):
            return
        index = self.query_one(OptionList).highlighted
        if index is not None and index < len(self.rows):
            self.project = self.rows[index].cwd
            self.query_one(Input).value = ""
            self.filter_rows()

    def navigation(self, columns=None):
        keys = {b.id: self.shortcuts.get(b.id, b.key).upper() for b in COMMANDS}
        def pack(parts):
            lines = []
            width = max(1, min(96, (columns or self.size.width) - 4))
            for part in parts:
                if not lines or Text.from_markup(lines[-1] + "  " + part).cell_len > width:
                    lines.append(part)
                else:
                    lines[-1] += "  " + part
            return "\n".join(lines)

        def link(action, label, key=None):
            return f"[@click=app.{action}][b]{key or keys[action]}[/b] {label}[/]"
        self.query_one("#welcome", Static).update("\n".join([
            link("agent_menu", "Start an agent", "Alt+M"),
            link("accounts", "Browse accounts"),
            link("workstation", "Open a shell workspace")]))
        wide = (columns or self.size.width) >= 80
        header = "Hide bar" if self.query_one("#entries").display else "Projects"
        detail = "Hide details" if self.query_one("#home").has_class("details") else "Details"
        primary = [link("agent_menu", "Agent", "Alt+M"), link("providers", "Providers", "Alt+P"), link("new", "New"),
                   link("workstation", "Tabs"), link("command_palette", "More", "Ctrl+P"),
                   link("quit", "Exit", "Esc")]
        self.query_one("#primary", Static).update(pack(primary))
        sections = [link("skins", "Skins"), link("accounts", "Accounts"),
                    link("history", "History"), link("header", header, "Alt+H")]
        if wide:
            sections.append(link("info", detail, "Alt+I"))
        self.query_one("#sections", Static).update(pack(sections))

    def on_mount(self):
        self.profile = None
        self.shortcuts = {}
        try:
            self.shortcuts = shortcuts()
            self.set_keymap(self.shortcuts)
        except (ValueError, OSError):
            self.notify("Check ~/.cdesk/shortcuts.toml. Using default shortcuts.", severity="warning")
        for skin in SKINS:
            self.register_theme(skin)
        self.theme_changed_signal.subscribe(self, lambda theme: self.draw_home())
        self.theme = load_skin()
        self.project = None
        self.all_chats = False
        self.provider_launch = None
        self.index = {}
        self.scanning = False
        self.revision = 0
        self.new_chat = False
        self.terminal_action = None
        self.action_search()
        self.action_reload()
        self.set_interval(10, self.refresh_idle)
        self.sky_timer = self.set_interval(0.25, self.advance_sky, pause=True)
        self.call_after_refresh(self.animate_mark)

    def start_sky(self):
        self.sky_frame = 0
        self.sky_timer.resume()
        self.advance_sky()

    def advance_sky(self):
        if not self.screen_stack or not self.screen_stack[0].query(Input):
            self.sky_timer.pause()
            return
        home = self.screen_stack[0]
        visible = self.screen is home and self.app_focus
        active = (visible and self.motion and self.animation_level == "full"
                  and self.effect != "Off" and self.sky_frame < FRAMES
                  and not home.query_one(Input).value)
        if not active:
            self.sky_timer.pause()
        for index, widget in enumerate(home.query("Matches, Welcome")):
            rows = {}
            if active and widget.display:
                rows = particles(*widget.size, self.sky_frame, self.theme, self.effect,
                                 self.current_theme.background, index)
            if rows != widget.points:
                widget.points = rows
                widget.refresh()
        self.sky_frame += 1

    def animate_mark(self):
        if not self.motion or self.animation_level != "full":
            return
        self.start_sky()
        brand = self.query_one("#brand", Static)
        total = len(artwork(self.theme)[2])

        def frame(index):
            if not self.screen_stack or not brand.is_mounted:
                return
            if index >= total or isinstance(self.screen, ModalScreen) or not self.motion:
                brand.update(signature(self.theme))
                return
            brand.update(signature(self.theme, index))
            brand.set_timer(0.04, lambda: frame(index + 1))

        frame(0)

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

    def action_providers(self):
        if self.profile and not isinstance(self.screen, ModalScreen):
            from .provider_menu import ProviderMenu
            self.push_screen(ProviderMenu(self.profile),
                             lambda choice: self.open_workstation(agent=choice) if choice else None)

    def action_agent_menu(self):
        if self.profile and not isinstance(self.screen, ModalScreen):
            from .agent_menu import AgentMenu
            self.push_screen(AgentMenu(self.profile),
                             lambda choice: self.open_workstation(agent=choice) if choice else None)

    def open_workstation(self, launch=None, agent=None):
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
        if agent:
            screen.initial_agent = agent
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
            def applied(_):
                self.draw_home()
                self.start_sky()
            self.push_screen(Skins(), applied)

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
                    self.select_session(session)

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
        if isinstance(self.screen, ModalScreen):
            return
        if not self.profile or not self.profile.launcher:
            self.action_models()
        else:
            self.new_chat = True
            self.exit()

    def action_history(self):
        if not isinstance(self.screen, ModalScreen):
            self.all_chats = False if self.project else not self.all_chats
            self.project = None
            self.query_one(Input).value = ""
            self.filter_rows()

    def action_codex(self):
        self.open_provider("codex")

    def action_opencode(self):
        self.open_provider("opencode")

    def action_accounts(self):
        self.open_provider()

    def open_provider(self, source=None):
        if isinstance(self.screen, ModalScreen):
            return
        from .providers import Providers

        def choose(result):
            if result == "claude":
                self.claude_accounts()
            elif result == "models":
                self.action_models()
            elif result:
                self.provider_launch = result
                self.exit()

        self.push_screen(Providers(source), choose)

    def claude_accounts(self):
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
        self.project = None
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
            self.navigation()
            self.query_one(OptionList).clear_options()
            self.query_one("#scope", Static).update(f"Cannot read Claude launcher: {error}. F5 retries.")
            return
        self.navigation()
        try:
            self.shared_history = self.profile.home in shared_histories(accounts())
        except OSError:
            self.shared_history = False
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
        matches = [s for s in self.sessions if query in f"{s.cwd} {s.title} {s.model}".casefold()]
        if self.project:
            matches = [s for s in matches if s.cwd == self.project]
        grouped = not self.project and not query and not self.all_chats
        counts = Counter(s.cwd for s in matches)
        projects = {}
        for session in matches:
            projects.setdefault(session.cwd, session)
        self.rows = list(projects.values())[:6] if grouped else matches
        labels = []
        names = Counter(path.name for path in projects)

        def column(value, width, style):
            field = Text(value, style=style)
            field.truncate(width, overflow="ellipsis", pad=True)
            return field

        for session in self.rows:
            name = session.cwd.name or str(session.cwd)
            if names[name] > 1:
                name = str(Path(session.cwd.parent.name) / name)
            label = column(name, 18, "bold")
            count = counts[session.cwd]
            label.append_text(column(f"{count} chats" if grouped and count > 1 else "", 10, "dim"))
            model = column(session.model, 15, self.theme_variables["secondary"])
            label.append_text(Text(session.title))
            # Keep the project and prompt readable on small terminals.
            if self.size.width >= 96 and session.model:
                label.truncate(58, overflow="ellipsis", pad=True)
                label.append("  ")
                label.append_text(model)
            label.no_wrap = True
            label.overflow = "ellipsis"
            labels.append(label)
        options = self.query_one(OptionList)
        options.clear_options().add_options(labels)
        welcome = self.query_one("#welcome", Static)
        welcome.display = not self.sessions or bool(self.project and not matches and not query)
        options.display = not welcome.display
        self.preview(self.rows[0] if self.rows else None)
        scope = f"Claude   /   {self.profile.home.name}     "
        if self.shared_history:
            scope += "Shared history   /   "
        if self.rows:
            options.highlighted = 0
            status = (f"Recent projects   {len(labels)}" if grouped
                      else f"Recent chats   {len(matches)}")
        elif self.sessions:
            status = "No matches. Try a shorter search."
        else:
            status = "No chats yet"
        if self.project:
            status = f"{self.project.name}   /   {len(matches)} chats   Ctrl+R Back"
        self.query_one("#scope", Static).update(scope + status)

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
            self.select_session(self.rows[0])

    def on_option_list_option_selected(self, event):
        self.select_session(self.rows[event.option_index])

    def select_session(self, session):
        try:
            require_workspace(session)
        except OSError:
            self.query_one("#scope", Static).update(
                f"Workspace unavailable. Choose another chat or restore {session.cwd}")
            return
        self.exit(session)


def main():
    if sys.argv[1:] in (["version"], ["--version"]):
        from importlib.metadata import PackageNotFoundError, version
        try:
            print("CDESK", version("cdesk-client"))
        except PackageNotFoundError:
            print("CDESK portable build")
        return
    if len(sys.argv) > 1:
        WorkspaceView("\n".join(sys.argv[1:])).run()
        return
    picker = Picker()
    selected = picker.run()
    if picker.provider_launch:
        argv, options = picker.provider_launch
        try:
            sys.exit(subprocess.call(argv, **options))
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            sys.exit(f"Cannot launch client: {error}")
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
