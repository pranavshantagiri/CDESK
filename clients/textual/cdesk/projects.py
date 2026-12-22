"""Project entry points. Only the GitHub button runs an external client."""
import asyncio
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import NamedTemporaryFile

from rich.text import Text
from textual import work
from textual.screen import ModalScreen
from textual.widgets import Input, OptionList, Static


def saved():
    return Path.home() / ".cdesk" / "folders.json"


def folders():
    try:
        values = json.loads(saved().read_text(encoding="utf8"))
        if isinstance(values, list):
            return [Path(v) for v in values[:12] if isinstance(v, str)
                    and v.isprintable() and Path(v).is_absolute()]
    except (OSError, ValueError, RecursionError):
        pass
    return []


def remember(folder):
    path = saved()
    path.parent.mkdir(exist_ok=True)
    paths = list(dict.fromkeys([folder, *folders()]))[:12]
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(json.dumps(list(map(str, paths))).encode())
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def github(*args):
    exe = shutil.which("gh.exe")
    if not exe or not Path(exe).is_absolute() or Path(exe).parent.resolve() == Path.cwd().resolve():
        raise ValueError("Install GitHub CLI outside the project and run gh auth login.")
    result = subprocess.run([exe, *args], stdin=subprocess.DEVNULL, cwd=Path.home(),
                            env=dict(os.environ, GH_PROMPT_DISABLED="1", GIT_TERMINAL_PROMPT="0"),
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            timeout=180 if args[1] == "clone" else 15)
    if result.returncode:
        raise ValueError("GitHub request failed. Check gh auth status, repository access and Git.")
    return result.stdout


def valid_repo(value):
    return bool(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,38}/[a-zA-Z0-9_.-]{1,100}", value)
                and value.split("/")[1] not in (".", ".."))


def repositories():
    raw = github("repo", "list", "--limit", "40", "--json", "nameWithOwner")
    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError("Unexpected GitHub response.")
    return [r["nameWithOwner"] for r in data[:40]
            if isinstance(r, dict) and isinstance(r.get("nameWithOwner"), str)
            and valid_repo(r["nameWithOwner"])]


def clone(repo, path):
    if not valid_repo(repo) or not path.is_absolute() or not path.parent.is_dir():
        raise ValueError("Choose an existing parent and a new folder name.")
    reserved = os.path.isreserved(path.name) if hasattr(os.path, "isreserved") else path.is_reserved()
    if os.path.lexists(path) or reserved:
        raise ValueError("Choose a new, unused folder name.")
    github("repo", "clone", repo, str(path))
    return path


class Projects(ModalScreen):
    BINDINGS = [("escape", "back", "Cancel")]
    DEFAULT_CSS = """
    Projects { align: center middle; background: $background; padding: 1 2; }
    Projects Static { height: auto; }
    Projects #project-title { color: $accent; text-style: bold; }
    Projects OptionList { height: 1fr; border: none; }
    Projects #project-help { color: $primary; }
    """
    busy = False
    repo = None

    def __init__(self, mode, sessions):
        super().__init__()
        self.mode = mode
        self.items = []
        if mode == "recent":
            self.items = list(dict.fromkeys([*folders(), *(s.cwd for s in sessions)]))

    def compose(self):
        yield Static({"folder": "Open a trusted folder", "recent": "Recent projects",
                      "github": "GitHub repositories"}[self.mode], id="project-title")
        yield Input(placeholder="owner/repository" if self.mode == "github" else "Paste a folder path")
        yield OptionList()
        yield Static(id="project-help", markup=False)
        yield Static("[b]Enter[/] Select    [b]Tab[/] Switch focus    [b]Esc[/] Back")

    def hint(self, message):
        self.query_one("#project-help", Static).update(message)

    def show_items(self):
        options = self.query_one(OptionList)
        options.clear_options().add_options([Text(str(item)) for item in self.items])
        if self.items:
            options.highlighted = 0
            options.focus()

    def on_mount(self):
        if self.mode == "github":
            self.fetch()
        elif self.mode == "recent":
            self.show_items()
            self.hint("Choose a trusted project." if self.items else "No recent folders. Paste a path above.")
        else:
            self.browse(Path.cwd())

    def browse(self, folder):
        try:
            with os.scandir(folder) as entries:
                dirs = []
                for entry in entries:
                    if not entry.name.startswith(".") and entry.is_dir(follow_symlinks=False):
                        dirs.append(Path(entry.path))
                        if len(dirs) == 100:
                            break
        except OSError:
            self.hint("Cannot read folder. Enter another location.")
            return
        self.items = [folder.parent, *sorted(dirs)]
        self.show_items()
        field = self.query_one(Input)
        field.value = str(folder)
        field.focus()
        self.hint("Enter opens the path above. Select a subfolder below to explore.")

    def action_back(self):
        if self.busy and self.repo:
            self.hint("Clone in progress. Wait for Git to finish.")
        else:
            self.dismiss()

    def on_option_list_option_selected(self, event):
        event.stop()
        if self.busy or self.repo or event.option_index >= len(self.items):
            return
        value = self.items[event.option_index]
        if self.mode == "folder":
            self.browse(value)
        elif self.mode == "github":
            self.destination(value)
        else:
            self.dismiss(value)

    def destination(self, value):
        if not valid_repo(value):
            self.hint("Use owner/repository, for example octocat/Hello-World.")
            return
        self.repo = value
        field = self.query_one(Input)
        self.query_one(OptionList).display = False
        field.value = str(Path.home() / value.split("/")[1])
        field.focus()
        self.hint(f"Clone {value} into a NEW folder above? Enter confirms. Esc cancels.")

    def on_input_submitted(self, event):
        event.stop()
        if self.busy:
            return
        value = event.value.strip().strip('"')
        if self.mode == "github" and not self.repo:
            self.destination(value)
            return
        if not value:
            self.hint("Enter a path first.")
            return
        try:
            path = Path(value).expanduser().absolute()
        except (OSError, RuntimeError, ValueError):
            self.hint("Invalid path.")
            return
        if self.repo:
            self.fetch(path)
        else:
            self.dismiss(path)

    @work(exclusive=True)
    async def fetch(self, path=None):
        self.busy = True
        self.hint("Cloning..." if path else "Loading your repositories...")
        try:
            if path:
                self.dismiss(await asyncio.to_thread(clone, self.repo, path))
            else:
                self.items = await asyncio.to_thread(repositories)
                self.show_items()
                self.hint("Choose a repository or type owner/repository above.")
        except subprocess.TimeoutExpired:
            self.hint("GitHub timed out. Check your connection and any partial download.")
        except (OSError, ValueError, TypeError) as error:
            self.hint(str(error))
        finally:
            self.busy = False
