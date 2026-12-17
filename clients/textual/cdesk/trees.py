"""Optional, on-demand Git worktree controls."""
import asyncio
import subprocess
from pathlib import Path

from rich.text import Text
from textual import work
from textual.containers import Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Footer, Input, OptionList, Static

from . import isolation
from .models import Models
from .persistent import daemon_path
from .review import render_patch
from .terminals import hosts


def check_running_hosts(tree):
    """Check CDESK's recorded launch paths, including detached sessions."""
    exe = daemon_path()
    if not exe.is_file():
        raise ValueError("Cannot check for running terminals. Install the host before cleanup.")
    for row in hosts(exe):
        if row[1] != "running":
            continue
        if len(row) != 5 or not Path(row[4]).is_absolute():
            raise ValueError("Cannot verify the launch folder for a running terminal.")
        path = Path(row[4])
        if path.is_relative_to(tree.path) or (len(row[4]) >= 240 and tree.path.is_relative_to(path.parent)):
            raise ValueError(f"Exit terminal #{row[0]} before removing its worktree.")


class AgentPrompt(ModalScreen):
    BINDINGS = [("escape", "cancel", "Cancel")]
    DEFAULT_CSS = """
    AgentPrompt { align: center middle; }
    AgentPrompt Vertical { background: $surface; padding: 1; width: 78;
        max-width: 98%; height: auto; max-height: 95%; border: round $primary; }
    """

    def __init__(self, prompt, expected=None):
        super().__init__()
        self.prompt = prompt
        self.expected = expected

    def compose(self):
        with Vertical():
            yield Static(self.prompt, markup=False)
            yield Input(placeholder="Agent name", max_length=40)
            yield Static("Enter to confirm   |   Esc to cancel", id="hint")

    def action_cancel(self):
        self.dismiss()

    def on_input_changed(self, event):
        event.stop()

    def on_input_submitted(self, event):
        event.stop()
        name = event.value.strip()
        if not name or (self.expected and name != self.expected):
            self.query_one("#hint", Static).update("Check the agent name or press Esc to cancel.")
            return
        self.dismiss(name)


class TreeReview(ModalScreen):
    BINDINGS = [("escape", "back", "Back")]

    def __init__(self, tree, patch):
        super().__init__()
        self.worktree = tree
        self.patch = patch

    def compose(self):
        yield Static(f"{self.worktree.branch}  →  {self.worktree.target}    |    Esc to return", markup=False)
        with VerticalScroll():
            yield Static(render_patch(self.patch, False), markup=False)
        yield Footer()

    def on_mount(self):
        self.query_one(VerticalScroll).focus()

    def action_back(self):
        self.dismiss()


class Trees(ModalScreen):
    BINDINGS = [
        ("n", "new", "New"), ("f1", "models", "Models"), ("f2", "shell", "Shell"),
        ("m", "merge", "Merge"), ("delete", "remove", "Remove"),
        ("f5", "reload", "Refresh"), ("escape", "back", "Back"),
    ]
    DEFAULT_CSS = """
    Trees { background: $background; }
    Trees OptionList { height: 1fr; }
    Trees Static { height: auto; }
    """

    def __init__(self, cwd):
        super().__init__()
        self.cwd = cwd
        self.rows = []
        self.busy = False

    def compose(self):
        yield Static("Git worktrees", id="repo", markup=False)
        yield Static("N create   |   Enter review   |   F1 model   |   F2 shell\n"
                     "Commit inside the worktree before merging. F5 refreshes branch tips.")
        yield OptionList()
        yield Static(id="result", markup=False)
        yield Footer()

    def on_mount(self):
        self.action_reload()

    def selected(self):
        index = self.query_one(OptionList).highlighted
        if not self.busy and index is not None and index < len(self.rows):
            return self.rows[index]

    def action_back(self):
        if not self.busy:
            self.dismiss()

    def action_reload(self):
        tree = self.selected()
        self.start("refresh", tree)

    def start(self, action, arg=None):
        if not self.busy:
            self.busy = True
            self.query_one("#result", Static).update("Checking Git…")
            self.perform(action, arg)

    @work
    async def perform(self, action, arg):
        result = self.query_one("#result", Static)
        message = ""
        try:
            root = await asyncio.to_thread(isolation.discover, self.cwd)
            self.query_one("#repo", Static).update(f"Git worktrees   |   {root}")
            if action == "review":
                patch = await asyncio.to_thread(isolation.inspect_tree, root, arg)
                result.update("")
                self.app.push_screen(TreeReview(arg, patch))
                return
            if action == "create":
                arg = await asyncio.to_thread(isolation.create, root, arg)
                message = f"Created {arg.branch}."
            elif action == "merge":
                await asyncio.to_thread(isolation.merge, root, arg)
                message = f"Merged {arg.branch}."
            elif action == "remove":
                await asyncio.to_thread(check_running_hosts, arg)
                await asyncio.to_thread(isolation.remove, root, arg)
                message = f"Removed worktree. Branch {arg.branch} retained."
            self.rows = await asyncio.to_thread(isolation.trees, root)
            options = self.query_one(OptionList)
            options.clear_options()
            for index, row in enumerate(self.rows):
                status = "   LOCKED" if row.locked else ""
                options.add_option(Text(f"{row.agent}   {row.branch}   {row.head[:8]}{status}\n"
                                        f"  {row.path}"))
                if index == 0 or (arg and row.path == arg.path):
                    options.highlighted = index
            options.focus()
            result.update(message or ("Press N to create your first worktree." if not self.rows else ""))
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            if action == "refresh" or message:
                self.rows = []
                self.query_one(OptionList).clear_options()
            result.update(f"{message} {exc}   |   F5 to refresh".strip())
        finally:
            self.busy = False

    def on_option_list_option_selected(self, event):
        event.stop()
        tree = self.selected()
        if tree:
            self.start("review", tree)

    def action_new(self):
        if not self.busy:
            prompt = AgentPrompt("Create from the current commit. Use letters, numbers or hyphens.")
            self.app.push_screen(prompt, lambda name: self.start("create", name) if name else None)

    def confirm(self, action):
        tree = self.selected()
        if tree:
            if action == "merge":
                prompt = (f"Merge {tree.branch} ({tree.head[:8]}) into {tree.target} "
                          f"({tree.base[:8]})?\nCommit your changes in the worktree first.")
            else:
                prompt = f"Remove {tree.path}?\nStop its agents first. Branch {tree.branch} will remain."
            dialog = AgentPrompt(f"{prompt}\nType {tree.agent} to confirm.", tree.agent)
            self.app.push_screen(dialog, lambda name: self.start(action, tree) if name else None)

    def action_merge(self):
        self.confirm("merge")

    def action_remove(self):
        self.confirm("remove")

    def action_shell(self):
        tree = self.selected()
        if tree:
            self.dismiss((tree, None))

    def action_models(self):
        tree = self.selected()
        if tree:
            self.app.push_screen(Models(), lambda spec: self.dismiss((tree, spec)) if spec else None)
