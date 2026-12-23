"""Pick an existing terminal or request an explicit persistent Claude launch."""
import asyncio
from pathlib import Path
import re
import subprocess

from rich.text import Text
from textual import work
from textual.screen import ModalScreen
from textual.widgets import Footer, Header, OptionList, Static

from .sessions import Profile, Session


def daemon(exe: Path, *args):
    return subprocess.run(
        [exe, *args], capture_output=True, stdin=subprocess.DEVNULL,
        encoding="utf-8", errors="replace", timeout=15 if args[:1] == ("stop",) else 5, check=True,
    ).stdout


def hosts(exe: Path):
    output = daemon(exe, "list", "--details")
    rows = []
    for line in output.splitlines():
        state, *details = line.split("\t")
        if len(details) not in (0, 3):
            continue
        match = re.fullmatch(r"([1-9][0-9]{0,9}) (running|exit=[0-9]{1,10})", state)
        if match and int(match[1]) <= 0xFFFFFFFF:
            rows.append((*match.groups(), *details))
    if output.strip() and not rows:
        raise ValueError("Unrecognized host list")
    return rows


class StopHost(ModalScreen):
    BINDINGS = [("escape", "cancel", "Cancel"), ("n", "cancel", "Cancel"),
                ("y", "confirm", "Stop")]
    DEFAULT_CSS = """
    StopHost { align: center middle; }
    StopHost Static { width: 54; max-width: 96%; height: auto; padding: 1 2;
        border: round $error; background: $surface; }
    """

    def __init__(self, exe, host):
        super().__init__()
        self.exe = exe
        self.host = host
        self.stopping = False

    def compose(self):
        yield Static(f"Stop terminal #{self.host} for all viewers?\n"
                     "Unsaved work may be lost.\n\n[b]Y[/] Stop     [b]Esc[/] Cancel")

    def action_cancel(self):
        if not self.stopping:
            self.dismiss()

    async def action_confirm(self):
        if self.stopping:
            return
        self.stopping = True
        self.query_one(Static).update(f"Stopping terminal #{self.host}...")
        try:
            await asyncio.to_thread(daemon, self.exe, "stop", self.host)
        except (OSError, subprocess.SubprocessError):
            self.notify(f"Could not confirm stop for #{self.host}. Refresh hosts.", severity="error")
            self.dismiss()
        else:
            self.dismiss(self.host)


class Terminals(ModalScreen):
    TITLE = "Persistent terminals"
    BINDINGS = [
        ("escape", "back", "Back"),
        ("ctrl+delete", "stop_host", "Stop"),
        ("f5", "refresh_hosts", "Refresh"),
        ("delete", "clear_finished", "Clear finished"),
        ("ctrl+n", "new_host", "New Claude"),
        ("ctrl+r", "resume_host", "Resume chat"),
    ]
    CSS = """
    Terminals .section { color: $primary; text-style: bold; margin-top: 1; }
    Terminals OptionList { height: 1fr; border: none; }
    """

    def __init__(self, exe: Path, profile: Profile, session: Session | None):
        super().__init__()
        self.exe = exe
        self.profile = profile
        self.session = session
        self.rows = []

    def compose(self):
        yield Header()
        yield Static("Existing terminals · All profiles", classes="section")
        yield Static(id="host-status", markup=False)
        yield OptionList()
        yield Static(f"Start persistent Claude · {self.profile.home.name}",
                     classes="section", markup=False)
        yield Static(f"Ctrl+N   New chat in {Path.cwd()}", markup=False)
        if self.session:
            yield Static(f"Ctrl+R   Resume {self.session.title}\n         {self.session.cwd}",
                         markup=False)
        else:
            yield Static("Select a chat in the picker to enable resume.")
        yield Footer()

    def on_mount(self):
        self.query_one(OptionList).focus()
        self.action_refresh_hosts()

    def check_action(self, action, parameters):
        if action == "resume_host" and not self.session:
            return False
        if action == "clear_finished":
            return self.finished_host() is not None
        return True

    def finished_host(self):
        if self.rows:
            index = self.query_one(OptionList).highlighted
            if index is not None and 0 <= index < len(self.rows):
                host, state, *_ = self.rows[index]
                if state.startswith("exit="):
                    return host
        return None

    def on_option_list_option_highlighted(self):
        self.refresh_bindings()

    def action_stop_host(self):
        index = self.query_one(OptionList).highlighted
        if index is not None and index < len(self.rows):
            host = self.rows[index][0]
            self.app.push_screen(StopHost(self.exe, host),
                                 lambda stopped: self.load_hosts() if stopped else None)

    def action_clear_finished(self):
        host = self.finished_host()
        if host is not None:
            self.load_hosts(host)

    def action_refresh_hosts(self):
        self.load_hosts()

    @work(exclusive=True)
    async def load_hosts(self, clear=None):
        status = self.query_one("#host-status", Static)
        options = self.query_one(OptionList)
        options.clear_options()
        self.rows = []
        self.refresh_bindings()
        if clear is not None:
            status.update(f"Clearing finished terminal #{clear}…")
            try:
                await asyncio.to_thread(daemon, self.exe, "clear", clear)
            except (OSError, subprocess.SubprocessError):
                status.update(f"Could not confirm clearing #{clear}. Press F5 to refresh.")
                return
        status.update("Looking for terminals…")
        try:
            self.rows = await asyncio.to_thread(hosts, self.exe)
        except FileNotFoundError:
            status.update("Missing cdeskd. Run cargo build -p cdesk-daemon, then F5.")
            return
        except subprocess.TimeoutExpired:
            status.update("Listing terminals timed out. F5 retries.")
            return
        except (OSError, subprocess.SubprocessError, ValueError):
            status.update("Could not list terminals. Check cdeskd and press F5.")
            return
        if not self.rows:
            status.update("No terminals yet.")
            return
        for host, state, *details in self.rows:
            label = Text(f"#{host}   {state}", style="bold" if state == "running" else "dim")
            if details:
                program, profile, workspace = details
                label.append(f"   {program}   ·   {profile or 'profile unknown'}", style="bold")
                label.append(f"\n{workspace or 'Workspace unknown'}", style="dim")
            options.add_option(label)
        options.highlighted = 0
        self.refresh_bindings()
        status.update("Enter attaches to the original profile. Ctrl+] detaches.")

    def on_option_list_option_selected(self, event):
        event.stop()
        if event.option_index < len(self.rows):
            self.dismiss(("attach", self.rows[event.option_index][0]))

    def action_back(self):
        self.dismiss()

    def action_new_host(self):
        self.dismiss(("new", None))

    def action_resume_host(self):
        if self.session:
            self.dismiss(("resume", self.session))
