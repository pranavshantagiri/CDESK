"""On-demand transcript search. Keep only the matching excerpts in memory."""
import json
from pathlib import Path
from uuid import UUID

from rich.text import Text
from textual import work
from textual.screen import ModalScreen
from textual.widgets import Footer, Header, Input, OptionList, Static
from textual.worker import get_current_worker

from .sessions import Session


def messages(path, cancelled):
    key = path.stem
    if len(key) != 36 or str(UUID(key)) != key:
        return
    with path.open("rb") as stream:
        for raw in stream:
            if cancelled():
                return
            try:
                row = json.loads(raw)
            except (ValueError, RecursionError):
                continue
            if not isinstance(row, dict) or row.get("sessionId") != key or row.get("isSidechain"):
                continue
            role = row.get("type")
            payload = row.get("message")
            if role not in ("user", "assistant") or not isinstance(payload, dict):
                continue
            body = payload.get("content")
            if isinstance(body, list):
                body = " ".join(block["text"] for block in body
                                if isinstance(block, dict) and block.get("type") == "text"
                                and isinstance(block.get("text"), str))
            if isinstance(body, str) and body.strip():
                yield role, row.get("cwd"), " ".join(body.split())


def first_match(path, needle, cancelled):
    session = excerpt = None
    for role, cwd, body in messages(path, cancelled):
        if not session and role == "user" and isinstance(cwd, str) and Path(cwd).is_absolute():
            title = "".join(c for c in body[:120] if c.isprintable())
            session = Session(path.stem, Path(cwd), title)
        if not excerpt and needle in body.casefold():
            start = max(0, body.casefold().index(needle) - 45)
            excerpt = role + " · " + "".join(c for c in body[start:start + 160] if c.isprintable())
        if session and excerpt:
            return session, excerpt


def search(root, query, cancelled=lambda: False):
    needle = " ".join(query.split()).casefold()
    if not needle:
        return []
    files = []
    for path in root.glob("*/*.jsonl"):
        if cancelled():
            return []
        try:
            files.append((path.stat().st_mtime_ns, path))
        except OSError:
            continue
    hits = []
    for _, path in sorted(files, reverse=True):
        if cancelled():
            return []
        try:
            hit = first_match(path, needle, cancelled)
        except (OSError, ValueError):
            continue
        if hit:
            hits.append(hit)
            if len(hits) == 50:
                break
    return hits


class Messages(ModalScreen):
    TITLE = "Search conversations"
    BINDINGS = [("escape", "back", "Back"), ("ctrl+f", "edit", "Edit search")]

    def __init__(self, home, query):
        super().__init__()
        self.home = home
        self.initial = query
        self.hits = []
        self.pending = None

    def compose(self):
        yield Header()
        yield Input(value=self.initial, placeholder="Search user and assistant messages")
        yield Static(markup=False)
        yield OptionList()
        yield Footer()

    def on_mount(self):
        self.action_edit()
        self.clear_results()

    def action_edit(self):
        self.query_one(Input).focus()

    def action_back(self):
        if self.pending:
            self.pending.cancel()
        self.dismiss()

    def clear_results(self):
        if self.pending:
            self.pending.cancel()
        self.hits = []
        self.query_one(OptionList).clear_options()
        self.query_one(Static).update(f"{self.home.name}   Enter to search this profile")

    def on_input_changed(self, event):
        event.stop()
        self.clear_results()

    def on_input_submitted(self, event):
        event.stop()
        self.clear_results()
        if event.value.strip():
            self.query_one(Static).update("Searching conversations…   Esc to cancel")
            self.pending = self.scan(event.value)

    @work(thread=True, exclusive=True)
    def scan(self, query):
        worker = get_current_worker()
        hits = search(self.home / "projects", query, lambda: worker.is_cancelled)
        if not worker.is_cancelled:
            self.app.call_from_thread(self.show_results, worker, hits)

    def show_results(self, worker, hits):
        if worker is not self.pending or worker.is_cancelled or not self.is_mounted:
            return
        self.hits = hits
        options = self.query_one(OptionList)
        for session, excerpt in hits:
            label = Text(session.title, style="bold")
            label.append(f"\n{excerpt}\n{session.cwd}", style="dim")
            options.add_option(label)
        if hits:
            options.highlighted = 0
            options.focus()
        status = f"{len(hits)} shown · newest first · Enter to resume" if hits else "No matches"
        self.query_one(Static).update(status)

    def on_option_list_option_selected(self, event):
        event.stop()
        if self.hits:
            self.dismiss(self.hits[event.option_index][0])
