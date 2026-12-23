"""Bottom sheet for picking a profile and model without replacing live clients."""
import asyncio
from dataclasses import dataclass
import http.client
import json
import os
from pathlib import Path

from rich.text import Text
from textual import work
from .motion import reveal
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, OptionList, Static

from .models import PRESETS, installed_models, model_command, parse
from .sessions import Profile, accounts, shared_histories

NAMES = {"claude": "Claude", "opencode": "OpenCode", "codex": "Codex", "ollama": "Ollama"}
COMMAND = {"claude": "/model", "codex": "/model", "opencode": "/models"}


@dataclass(frozen=True)
class Launch:
    profile: Profile
    spec: str

    @property
    def client(self):
        return self.spec.partition(":")[0]

    @property
    def label(self):
        name = NAMES[self.client]
        if self.client == "claude":
            name += " / " + self.profile.home.name
        return name + " / " + (self.spec.partition(":")[2] or "default")


def cached_codex():
    """Read only the local model catalogue on request. Treat names as suggestions."""
    home = os.environ.get("CODEX_HOME") or Path.home() / ".codex"
    path = Path(home) / "models_cache.json"
    if not path.is_absolute():
        return []
    try:
        with path.open("rb") as stream:
            data = json.loads(stream.read(2 * 1024 * 1024))
        if not isinstance(data, dict) or not isinstance(data.get("models"), list):
            return []
        result = []
        for row in data["models"][:100]:
            if not isinstance(row, dict) or row.get("visibility") != "list":
                continue
            slug = row.get("slug")
            if isinstance(slug, str):
                try:
                    parse("codex:" + slug)
                except ValueError:
                    continue
                result.append(slug)
        return list(dict.fromkeys(result))
    except (ValueError, OSError, RecursionError):
        return []


class AgentMenu(ModalScreen):
    BINDINGS = [("escape", "back", "Back"), ("left", "back", "Back"),
                ("right", "forward", "Open"), ("f5", "scan", "Scan local models")]
    DEFAULT_CSS = """
    AgentMenu { align: left bottom; background: $background 35%; }
    AgentMenu #agents { width: 68; max-width: 100%; height: auto; max-height: 100%;
        border: round $primary; background: $surface; padding: 0 1; }
    AgentMenu #agents Static { height: auto; margin: 0; }
    AgentMenu #agents #agent-title { color: $accent; text-style: bold; }
    AgentMenu #agents #agent-help { color: $foreground; }
    AgentMenu #agents OptionList { height: auto; max-height: 10; margin: 0; border: none;
        background: $surface; padding: 0; }
    AgentMenu #agents Input { margin: 0; border: none; height: 1; padding: 0 1; }
    """

    def __init__(self, profile, tabs=(), command=None):
        super().__init__()
        self.profile = profile
        self.tabs = tabs
        self.command = command
        self.client = None
        self.root_index = 0
        self.rows = []
        self.local = {}

    def compose(self):
        with Vertical(id="agents"):
            yield Static(id="agent-title", markup=False)
            yield OptionList()
            yield Input(id="agent-id")
            yield Static(id="agent-help", markup=False)

    def on_mount(self):
        reveal(self.query_one("#agents"))
        self.root()

    def show_rows(self, title, items, hint, index=0):
        self.rows = [item[0] for item in items]
        options = self.query_one(OptionList)
        options.clear_options().add_options([Text(item[1]) for item in items])
        options.highlighted = index
        self.query_one("#agent-title", Static).update(title)
        self.hint(hint)
        options.focus()

    def hint(self, text):
        self.query_one("#agent-help", Static).update(text)

    def root(self):
        self.client = None
        self.query_one(Input).display = False
        try:
            found = accounts()
        except OSError:
            found = []
        profiles = list(dict.fromkeys([self.profile, *found]))
        shared = shared_histories(profiles)
        items = [(("claude", p), f"Claude     /  {p.home.name}" +
                  ("   shared history" if p.home in shared else "") + "   >") for p in profiles]
        items.extend(((key, self.profile), f"{name}   >") for key, name in NAMES.items() if key != "claude")
        items.insert(-1, (("providers", None), "All providers   /   Browse or add   >"))
        if self.command:
            items.insert(0, (("insert", self.command), f"Insert {self.command} into this tab   (no Enter)"))
        items.extend((("tab", host), f"Switch   /  {label}   #{host}") for host, label in self.tabs)
        self.show_rows("Agents   /   Choose a profile or client", items,
                       "Enter  Choose     Esc  Close     Profiles are local folders.",
                       min(self.root_index, len(items) - 1))

    def models(self):
        client = self.client
        rows = []
        if client != "ollama":
            rows.append((client, "Configured default"))
        if client == "claude":
            rows.extend(("claude:" + m, m.title()) for m in ("sonnet", "opus", "haiku"))
        if client == "codex":
            rows.extend(("codex:" + m, m + "   (cached)") for m in cached_codex())
        if client in ("ollama", "opencode"):
            choices = {k: v for k, v in PRESETS.items() if k.startswith(client + ":")}
            if client == "ollama":
                rows.extend(self.local.items())
                choices = {k: v for k, v in choices.items() if k not in self.local}
            rows.extend(choices.items())
        field = self.query_one(Input)
        field.display = True
        field.value = ""
        field.placeholder = "Tab   Custom " + ("provider/model" if client == "opencode" else "model ID")
        name = NAMES[client] + ("   /   " + self.selected.home.name if client == "claude" else "")
        note = ("F5 scans local models. Presets may download weights." if client == "ollama"
                else "Hosted use may cost money and send project data.")
        self.show_rows(name + "   /   Model", rows, "Enter  New tab    Esc  Back\n" + note)

    @work(exclusive=True)
    async def action_scan(self):
        if self.client != "ollama":
            return
        self.hint("Checking local Ollama...")
        try:
            self.local = await asyncio.to_thread(installed_models)
            if self.client == "ollama":
                self.models()
                self.hint(f"{len(self.local)} installed. Presets may download weights. Esc  Back")
        except (ValueError, OSError, TypeError, KeyError, http.client.HTTPException):
            if self.client == "ollama":
                self.hint("Cannot reach Ollama. Check port 11434 and retry F5.")

    def action_forward(self):
        if self.client is None:
            self.query_one(OptionList).action_select()

    def action_back(self):
        if self.client:
            self.root()
        else:
            self.dismiss()

    def launch(self, spec):
        try:
            model_command(spec, self.selected)
        except (ValueError, OSError) as error:
            self.hint(str(error))
            return
        self.dismiss(Launch(self.selected, spec))

    def on_input_submitted(self, event):
        event.stop()
        if self.client:
            self.launch(self.client + ":" + event.value.strip())

    def on_input_changed(self, event):
        event.stop()

    def on_option_list_option_selected(self, event):
        event.stop()
        choice = self.rows[event.option_index]
        if self.client:
            self.launch(choice)
        elif choice[0] == "providers":
            from .provider_menu import ProviderMenu

            def selected(result):
                if result:
                    self.dismiss(result)

            self.app.push_screen(ProviderMenu(self.profile), selected)
        elif choice[0] in ("tab", "insert"):
            self.dismiss(choice)
        else:
            self.root_index = event.option_index
            self.client, self.selected = choice
            self.models()
