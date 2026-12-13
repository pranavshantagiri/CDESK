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
        encoding="utf-8", errors="replace", timeout=5, check=True,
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


class Terminals(ModalScreen):
    TITLE = "Persistent terminals"
    BINDINGS = [
        ("escape", "back", "Back"),
        ("f5", "refresh_hosts", "Refresh"),
        ("delete", "clear_finished", "Clear finished"),
        ("ctrl+n", "new_host", "New Claude"),
        ("ctrl+r", "resume_host", "Resume chat"),
    ]
    CSS = """
    Terminals .section { color: $primary; text-style: bold; margin-top: 1; }
    Terminals OptionList { height: 1fr; }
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
            label = Text(f"#{host}   {state}")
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
