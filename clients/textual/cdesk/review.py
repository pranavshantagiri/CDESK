"""On-demand review of the current Git workspace, independent of chat history."""
import asyncio
from itertools import zip_longest
import os
from pathlib import Path
import shutil
import subprocess
from threading import Timer

from rich.table import Table
from rich.text import Text
from textual import work
from textual.containers import VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Footer, Static


PREVIEW_BYTES = 1024 * 1024


def git_output(cmd, cwd, env):
    # Read a bounded prefix even when a generated file is one enormous line.
    with subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as child:
        timer = Timer(8, child.kill)
        timer.start()
        try:
            data = child.stdout.read(PREVIEW_BYTES + 1)
            if len(data) > PREVIEW_BYTES:
                child.kill()
                return data[:PREVIEW_BYTES].decode("utf-8", "replace") + "\n… Preview capped at 1 MiB."
            if child.wait():
                raise ValueError("Git could not inspect this workspace. Check repository access or timeout.")
            return data.decode("utf-8", "replace")
        finally:
            timer.cancel()


def snapshot(cwd, staged):
    if not cwd.is_dir():
        raise ValueError("This workspace directory is unavailable.")
    exe = shutil.which("git")
    if not exe:
        raise ValueError("Git was not found on PATH.")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}

    def git(*args):
        cmd = [exe, "--no-pager", "--no-optional-locks", "-c", "core.fsmonitor=false",
               "-c", "core.quotePath=false", *args]
        return git_output(cmd, cwd, env)

    root = git("rev-parse", "--show-toplevel").rstrip("\r\n")
    cwd = Path(root)
    flags = ["--cached"] if staged else []
    patch = git("diff", "--no-ext-diff", "--no-textconv", "--no-color",
                "--ignore-submodules=all", *flags, "--")
    if not staged:
        names = git("ls-files", "--others", "--exclude-standard", "--")
        if names:
            patch += "\nUntracked files (names only)\n" + names
    return root, patch


def literal(line):
    return "".join(c for c in line.expandtabs(4) if c.isprintable())


def render_patch(patch, split):
    if not patch:
        return Text("No changes in this view. Press Tab to switch.")
    lines = patch.split("\n", 1200)
    truncated = len(lines) > 1200
    rows = [literal(line[:1000]) for line in lines[:1200]]
    if truncated or any(len(line) > 1000 for line in lines[:1200]):
        rows.append("… Preview limited to 1,200 lines and 1,000 characters per line.")
    table = Table.grid(expand=True, padding=(0, 1))
    table.add_column(ratio=1)
    if split:
        table.add_column(ratio=1)
        table.add_row(Text("Before", style="bold"), Text("After", style="bold"))
    removed, added = [], []

    def flush():
        if split:
            for left, right in zip_longest(removed, added, fillvalue=Text()):
                table.add_row(left, right)
        removed.clear()
        added.clear()

    hunk = False
    for line in rows:
        if line.startswith(("diff --git ", "Untracked files (names only)")):
            hunk = False
        if line.startswith("@@"):
            hunk = True
        if hunk and line.startswith(("-", "+")):
            minus = line.startswith("-")
            item = Text(line, style="red" if minus else "green")
            if split:
                (removed if minus else added).append(item)
            else:
                table.add_row(item)
        else:
            flush()
            item = Text(line, style="bold cyan" if line.startswith(("@@", "diff --git")) else "")
            table.add_row(item, item) if split else table.add_row(item)
    flush()
    return table


class Review(ModalScreen):
    BINDINGS = [("escape", "back", "Back"), ("tab", "toggle", "Staged / unstaged"),
                ("s", "layout", "Split / unified"), ("f5", "reload", "Refresh")]
    CSS = """
    Review { background: $background; }
    Review #review-title { background: $panel; margin: 0; padding: 0 1; }
    Review #review-scroll { height: 1fr; }
    Review #patch { margin: 0; }
    """

    def __init__(self, cwd):
        super().__init__()
        self.cwd = cwd
        self.staged = False
        self.patch = None

    def compose(self):
        yield Static("Reading workspace…", id="review-title", markup=False)
        with VerticalScroll(id="review-scroll"):
            yield Static(id="patch", markup=False)
        yield Footer()

    def on_mount(self):
        self.split = self.app.size.width >= 110
        self.query_one(VerticalScroll).focus()
        self.action_reload()

    def action_back(self):
        self.dismiss()

    def action_toggle(self):
        self.staged = not self.staged
        self.action_reload()

    def action_layout(self):
        self.split = not self.split
        if self.patch is not None:
            self.query_one("#patch", Static).update(render_patch(self.patch, self.split))

    @work(exclusive=True)
    async def action_reload(self):
        self.patch = None
        title = self.query_one("#review-title", Static)
        body = self.query_one("#patch", Static)
        mode = "Staged" if self.staged else "Unstaged"
        title.update(f"Git · {mode} · {self.cwd}")
        body.update("Reading workspace…")
        try:
            root, self.patch = await asyncio.to_thread(snapshot, self.cwd, self.staged)
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            body.update(str(error))
            return
        title.update(f"Git · {mode} · {root}")
        body.update(render_patch(self.patch, self.split))
        self.query_one(VerticalScroll).scroll_home(animate=False)
