"""Opt-in OpenCode catalog and private endpoint editor."""
import asyncio
import os
import subprocess

from rich.text import Text
from textual import work
from .motion import reveal
from textual.containers import VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, OptionList, Static

from . import gateways
from .agent_menu import Launch
from .models import model_command, parse
from .providers import check


def catalog():
    result = check("opencode", "models", "--pure")
    if result.returncode:
        raise ValueError("OpenCode could not list models.")
    groups = {}
    for line in result.stdout.decode(errors="replace").splitlines():
        provider, _, model = line.strip().partition("/")
        if provider.startswith("cdesk-"):
            continue
        try:
            parse(f"opencode:{provider}/{model}")
        except ValueError:
            continue
        groups.setdefault(provider, set()).add(model)
    return {key: sorted(groups[key]) for key in sorted(groups)}


def presets():
    base = os.environ.get("NEON_AI_GATEWAY_BASE_URL", "").rstrip("/")
    if base:
        try:
            base = gateways.endpoint(base).removesuffix("/v1") + "/v1"
        except ValueError:
            base = ""
    return {
        "FreeLLMAPI": ("freellmapi", "http://localhost:3001/v1", "", "FREELLMAPI_API_KEY"),
        "Neon AI Gateway": ("neon", base, "", "NEON_AI_GATEWAY_TOKEN"),
        "Custom OpenAI-compatible": ("", "", "", ""),
    }


class Dialog(VerticalScroll, can_focus=False):
    """Keep the tab order limited to controls inside scrollable dialogs."""


class ProviderForm(ModalScreen):
    BINDINGS = [("escape", "cancel", "Cancel")]
    DEFAULT_CSS = """
    ProviderForm { align: center middle; background: $background; }
    ProviderForm VerticalScroll { width: 66; max-width: 100%; height: auto; max-height: 100%;
        background: $surface; border: round $primary; padding: 0 1; }
    ProviderForm Static { height: auto; color: $text-muted; }
    ProviderForm Input { height: 1; border: none; padding: 0 1; margin-bottom: 1; }
    ProviderForm Input:focus { border: none; background: $primary 15%; }
    ProviderForm #save, ProviderForm #save:focus { height: 1; border: none; background: $primary; color: $text-primary; }
    ProviderForm #validation { color: $warning; }
    """

    def __init__(self, values, previous=None):
        super().__init__()
        self.values = values
        self.previous = previous

    def compose(self):
        alias, url, model, key = self.values
        with Dialog():
            yield Static("Name")
            yield Input(alias, placeholder="my-provider", id="alias", disabled=bool(self.previous))
            yield Static("Base URL   /   Trusted endpoints only")
            yield Input(url, placeholder="https://example.com/v1", id="endpoint")
            yield Static("Model ID")
            yield Input(model, placeholder="provider/model or model", id="model")
            yield Static("Environment variable   /   Leave blank for no key")
            yield Input(key, placeholder="MY_API_KEY", id="key")
            yield Static("Never paste tokens. Tab moves between fields. Esc cancels.", id="validation", markup=False)
            yield Button("Save provider", id="save")

    def on_mount(self):
        for field in self.query(Input):
            if not field.value:
                field.focus()
                break

    def action_cancel(self):
        self.dismiss()

    def on_input_changed(self, event):
        event.stop()

    def on_input_submitted(self, event):
        event.stop()
        if event.input.id == "key":
            self.save()
        else:
            self.focus_next()

    def on_button_pressed(self, event):
        event.stop()
        self.save()

    def save(self):
        alias, url, model, key = (field.value.strip() for field in self.query(Input))
        try:
            gateways.update(alias, gateways.definition(alias, url, model, key), self.previous)
        except (ValueError, OSError) as error:
            self.query_one("#validation", Static).update(str(error))
            return
        self.dismiss(alias)


class ProviderMenu(ModalScreen):
    BINDINGS = [("escape", "back", "Back"), ("f5", "scan", "OpenCode models"),
                ("a", "add", "Add"), ("e", "edit", "Edit"), ("d", "remove", "Remove"),
                ("y", "confirm", "Confirm")]
    DEFAULT_CSS = """
    ProviderMenu { align: center middle; background: $background 55%; }
    ProviderMenu VerticalScroll { width: 70; max-width: 100%; height: auto; max-height: 100%;
        border: round $primary; background: $surface; padding: 0 1; }
    ProviderMenu Static { height: auto; }
    ProviderMenu #provider-title { color: $accent; text-style: bold; margin-bottom: 1; }
    ProviderMenu #routes, ProviderMenu #routes:focus { height: auto; max-height: 12; border: none; padding: 0;
        background: $surface; }
    ProviderMenu #routes > .option-list--option-highlighted {
        background: $primary 17%; color: $primary; text-style: bold; }
    ProviderMenu #provider-help { margin-top: 1; color: $text-muted; }
    ProviderMenu #model-filter, ProviderMenu #model-filter:focus { border: none; height: 1; margin-bottom: 1; padding: 0 1; }
    """

    def __init__(self, profile):
        super().__init__()
        self.profile = profile
        self.groups = {}
        self.group = self.pending = None
        self.saved = {}

    def compose(self):
        with Dialog():
            yield Static(id="provider-title", markup=False)
            yield Input(placeholder="Filter models", id="model-filter")
            yield OptionList(id="routes")
            yield Static(id="provider-help", markup=False)

    def on_mount(self):
        reveal(self.query_one(Dialog))
        self.root()

    def hint(self, message):
        self.query_one("#provider-help", Static).update(message)

    def show_options(self, rows, selected=None):
        self.rows = [item for item, _ in rows]
        options = self.query_one(OptionList)
        options.clear_options().add_options([Text(label) for _, label in rows])
        if self.rows:
            options.highlighted = self.rows.index(selected) if selected in self.rows else 0

    def root(self, alias=None):
        self.group = self.pending = None
        self.query_one(Input).display = False
        self.query_one("#provider-title", Static).update("All providers   /   OpenCode")
        self.hint("A Add   E Edit   D Remove   F5 Refresh   Esc Back\nHosted models can send project data and incur charges.")
        try:
            self.saved = gateways.load()
        except (ValueError, OSError) as error:
            self.saved = {}
            self.hint(str(error))
        rows = [(("saved", key), f"{key:<18}  {value['model']}") for key, value in self.saved.items()]
        rows.extend((("group", key), f"{key:<18}  {len(models)} models  >")
                    for key, models in self.groups.items())
        rows.extend([(("scan", ""), "Browse OpenCode models   F5"),
                     (("connect", ""), "Connect an account   /   Run /connect in OpenCode")])
        rows.extend((("add", key), "+  " + key) for key in presets())
        self.show_options(rows, ("saved", alias))
        self.query_one(OptionList).focus()

    def action_back(self):
        if self.group or self.pending:
            self.root()
        else:
            self.dismiss()

    @work(exclusive=True)
    async def action_scan(self):
        if self.group or self.pending:
            return
        self.hint("Reading the OpenCode catalog...")
        try:
            groups = await asyncio.to_thread(catalog)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            if self.is_mounted:
                self.hint(str(error))
            return
        if self.app.screen is self and not self.group and not self.pending:
            self.groups = groups
            self.root()
            if not groups:
                self.hint("No models found. Open OpenCode and use /connect.")
            else:
                self.query_one(OptionList).highlighted = len(self.saved)

    def action_add(self):
        if not self.group and not self.pending:
            self.app.push_screen(ProviderForm(presets()["Custom OpenAI-compatible"]), self.root)

    def selected_alias(self):
        index = self.query_one(OptionList).highlighted
        if index is not None and not self.group and self.rows[index][0] == "saved":
            return self.rows[index][1]
        return None

    def action_edit(self):
        alias = self.selected_alias()
        if alias and not self.pending:
            entry = self.saved[alias]
            values = (alias, entry["url"], entry["model"], entry["key"])
            self.app.push_screen(ProviderForm(values, entry), self.root)

    def action_remove(self):
        if self.pending:
            return
        self.pending = self.selected_alias()
        if self.pending:
            self.hint(f"Remove {self.pending} from CDESK?   Y Remove   Esc Cancel")

    def action_confirm(self):
        if self.pending and self.pending != self.selected_alias():
            self.root()
            return
        if self.pending:
            try:
                gateways.update(self.pending, None, self.saved[self.pending])
            except (OSError, ValueError) as error:
                self.hint(str(error))
                self.pending = None
                return
            self.root()

    def filter_models(self, query):
        rows = [(("model", model), model) for model in self.groups[self.group]
                if query.lower() in model.lower()]
        self.show_options(rows)
        self.hint(f"{len(rows)} matches   Tab Filter   Enter Launch   Esc Back\nHosted models may charge for usage.")

    def on_input_changed(self, event):
        event.stop()
        if self.group:
            self.filter_models(event.value)

    def on_input_submitted(self, event):
        event.stop()
        self.query_one(OptionList).action_select()

    def on_option_list_option_selected(self, event):
        event.stop()
        if self.pending:
            return
        action, value = self.rows[event.option_index]
        if action == "scan":
            self.action_scan()
        elif action == "add":
            self.app.push_screen(ProviderForm(presets()[value]), self.root)
        elif action == "group":
            self.group = value
            self.query_one("#provider-title", Static).update("Models   /   " + value)
            field = self.query_one(Input)
            field.display = True
            field.value = ""
            self.filter_models("")
            self.query_one(OptionList).focus()
        else:
            spec = "opencode"
            if action == "saved":
                spec += f":cdesk-{value}/{self.saved[value]['model']}"
            elif action == "model":
                spec += f":{self.group}/{value}"
            try:
                model_command(spec, self.profile)
            except (ValueError, OSError) as error:
                self.hint(str(error))
                return
            self.dismiss(Launch(self.profile, spec))
