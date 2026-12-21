"""On-demand access to native provider histories and sign-in tools."""
import asyncio
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from rich.text import Text
from textual import work
from textual.screen import ModalScreen
from textual.widgets import OptionList, Static

from .models import model_command


def command(client, *args):
    argv, opts = model_command(client, None)
    path = Path(argv[0])
    if not path.is_absolute() or path.parent.resolve() == Path.cwd().resolve():
        raise ValueError("Use a client installed outside the project on PATH.")
    return argv + list(args), opts


def check(client, *args):
    argv, _ = command(client, *args)
    return subprocess.run(argv, cwd=Path.home(), stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          timeout=8, env=dict(os.environ, NO_COLOR="1"))


def status(client):
    if client == "codex":
        result = check(client, "login", "status")
        raw = result.stdout.lower()
        if result.returncode == 0:
            if b"chatgpt" in raw:
                return "Codex   /   Signed in with ChatGPT"
            return "Codex   /   Signed in"
        if b"not logged in" in raw:
            return "Codex   /   Signed out. Run codex login to connect."
    elif client == "opencode":
        result = check(client, "auth", "list", "--pure")
        if result.returncode == 0:
            # Never echo CLI output, environment variables or account identifiers.
            count = re.search(rb"\b(\d{1,4}) credentials?\b", result.stdout)
            if count:
                return f"OpenCode   /   {int(count[1])} stored credentials. Use /connect in OpenCode."
    return "Status unavailable. Check sign-in inside the client."


def history():
    result = check("opencode", "session", "list", "--max-count", "20", "--format", "json", "--pure")
    if result.returncode:
        raise ValueError("OpenCode session list unavailable. Check the installed CLI version.")
    data = json.loads(result.stdout)
    if not isinstance(data, list):
        raise ValueError("Unexpected OpenCode response.")
    rows = []
    for row in data[:20]:
        if not isinstance(row, dict):
            continue
        sid, folder = row.get("id"), row.get("directory")
        if not isinstance(sid, str) or not re.fullmatch(r"ses_[A-Za-z0-9_-]{1,120}", sid):
            continue
        if not isinstance(folder, str) or not Path(folder).is_absolute() or not folder.isprintable():
            continue
        title = " ".join(str(row.get("title") or "Untitled").split())[:72]
        rows.append((sid, folder, "".join(c for c in title if c.isprintable())))
    return rows


def available(client):
    try:
        command(client)
        return "Ready"
    except (OSError, ValueError):
        return "CLI unavailable"


class Providers(ModalScreen):
    BINDINGS = [("escape", "back", "Back"), ("ctrl+s", "status", "Sign-in"),
                ("n", "new", "New")]
    DEFAULT_CSS = """
    Providers { background: $surface; padding: 1 2; }
    Providers Static { height: auto; }
    Providers #source-title { color: $accent; text-style: bold; margin-bottom: 1; }
    Providers OptionList { height: 1fr; border: none; background: $surface; }
    Providers #source-help { color: $text-muted; margin-top: 1; }
    """
    sources = ("claude", "codex", "opencode", "models", "chatgpt", "agnes")
    hints = {
        "claude": "Select a Claude profile to change the history shown on Home.",
        "codex": "Enter opens Codex history across folders. ChatGPT web chats stay in ChatGPT.",
        "opencode": "Enter lists recent local sessions. Use /connect in OpenCode to manage providers.",
        "models": "Browse installed Ollama models and hosted clients.",
        "chatgpt": "Web history and account switching are managed in ChatGPT. For coding sessions choose Codex.",
        "agnes": "Agnes account and history access are unavailable in this build.",
    }
    rows = None
    busy = False

    def __init__(self, source=None):
        super().__init__()
        self.source = source

    def on_mount(self):
        options = self.query_one(OptionList)
        if self.source in ("opencode", "codex"):
            options.highlighted = self.sources.index(self.source)
            self.call_after_refresh(options.action_select)

    def compose(self):
        profile = getattr(self.app, "profile", None)
        yield Static("Accounts   /   Conversation sources", id="source-title")
        yield OptionList(
            Text("Claude Code       " + (profile.home.name if profile else "Choose profile")),
            Text("Codex             " + available("codex") + "   /   ChatGPT or API"),
            Text("OpenCode          " + available("opencode") + "   /   Providers"),
            Text("Ollama + models   Local and hosted"),
            Text("ChatGPT web       Managed in ChatGPT"),
            Text("Agnes             " + ("CLI detected" if shutil.which("agnes.exe") else "No CLI detected")))
        yield Static(self.hints["claude"], id="source-help", markup=False)
        yield Static("[b]Enter[/] Open   [b]Ctrl+S[/] Check status   [b]N[/] New   [b]Esc[/] Back")

    def hint(self, text):
        self.query_one("#source-help", Static).update(text)

    def current(self):
        return self.sources[self.query_one(OptionList).highlighted or 0]

    def on_option_list_option_highlighted(self, event):
        event.stop()
        if self.rows:
            self.hint("Resume in " + self.rows[event.option_index][1] + "   /   Only open trusted projects.")
        elif not self.busy:
            self.hint(self.hints[self.current()])

    def action_back(self):
        if self.rows:
            self.rows = None
            self.query_one(OptionList).clear_options().add_options(self.original)
            self.query_one(OptionList).highlighted = 2
            self.hint(self.hints["opencode"])
        else:
            self.dismiss()

    def action_new(self):
        self.dismiss("models")

    def action_status(self):
        if self.busy:
            return
        client = "opencode" if self.rows else self.current()
        if client in ("codex", "opencode"):
            self.fetch(client)
        elif client == "claude":
            self.dismiss("claude")
        else:
            self.hint(self.hints[client])

    @work(exclusive=True)
    async def fetch(self, client=None):
        self.busy = True
        options = self.query_one(OptionList)
        options.disabled = True
        self.hint("Checking local client...")
        try:
            if client:
                self.hint(await asyncio.to_thread(status, client))
                return
            rows = await asyncio.to_thread(history)
            if not rows:
                self.hint("No OpenCode sessions with a project folder. N opens models.")
                return
            self.original = [options.get_option_at_index(i).prompt for i in range(options.option_count)]
            self.rows = rows
            options.clear_options().add_options([
                Text(f"{Path(folder).name}   /   {title}") for _, folder, title in rows])
            options.highlighted = 0
            self.hint("Resume in " + rows[0][1] + "   /   Only open trusted projects.")
        except (OSError, ValueError, subprocess.SubprocessError, RecursionError):
            self.hint("Client unavailable or incompatible. Check the CLI installation and PATH.")
        finally:
            self.busy = False
            options.disabled = False
            options.focus()

    def on_option_list_option_selected(self, event):
        event.stop()
        if self.busy:
            return
        try:
            if self.rows:
                sid, folder, _ = self.rows[event.option_index]
                if not Path(folder).is_dir():
                    self.hint("Project folder unavailable. Esc returns to sources.")
                    return
                argv, opts = command("opencode", "--session", sid)
                self.dismiss((argv, dict(opts, cwd=folder)))
                return
            client = self.sources[event.option_index]
            if client == "codex":
                self.dismiss(command(client, "resume", "--all"))
            elif client == "opencode":
                self.fetch()
            elif client in ("models", "claude"):
                self.dismiss(client)
            else:
                self.hint(self.hints[client])
        except (ValueError, OSError) as exc:
            self.hint(str(exc))
