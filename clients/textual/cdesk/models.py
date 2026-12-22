"""On-demand model launches and optional local discovery."""
import asyncio
import http.client
import json
import os
from pathlib import Path
import re
import shutil

from textual import work
from textual.screen import ModalScreen
from textual.widgets import Footer, Input, OptionList, Static

from .sessions import launch_command


OLLAMA_PORT = 11434

PRESETS = {
    "opencode": "OpenCode   /connect and /models",
    "codex": "Codex   configured model",
    "claude": "Claude Code   selected profile",
    "ollama:qwen2.5-coder:0.5b": "Local   Qwen Coder 0.5B   397 MB",
    "ollama:qwen3:0.6b": "Local   Qwen3 0.6B   522 MB",
    "opencode:opencode/big-pickle": "Hosted   Big Pickle   check free availability",
    "opencode:opencode/mimo-v2.6-flash-free": "Hosted   MiMo Flash   check free availability",
}


def parse(spec):
    client, sep, model = spec.partition(":")
    if client not in {"opencode", "codex", "claude", "ollama"}:
        raise ValueError("Use opencode, codex, claude or ollama.")
    if sep and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:+/-]{0,180}", model):
        raise ValueError("Enter a valid model ID.")
    if client == "opencode" and model and ("/" not in model or model.endswith("/")):
        raise ValueError("Use opencode:provider/model.")
    if client == "ollama" and not model:
        raise ValueError("Use ollama:model.")
    return client, model


def model_command(spec, profile):
    client, model = parse(spec)
    native = shutil.which(client + ".exe")
    if not native and client == "opencode":
        wrapper = shutil.which("opencode.cmd")
        if wrapper:
            candidate = Path(wrapper).parent / "node_modules/opencode-ai/bin/opencode.exe"
            if candidate.is_file():
                native = str(candidate)
    if not native:
        raise FileNotFoundError(f"Install {client}.exe and add it to PATH.")
    if client == "ollama":
        return [native, "run", model, "--keepalive", "1m"], {
            "env": dict(os.environ, OLLAMA_HOST=f"http://127.0.0.1:{OLLAMA_PORT}")}
    options = {}
    if client == "opencode" and model.startswith("cdesk-"):
        from .gateways import environment
        options["env"] = environment(model)
    if client == "claude":
        if not profile:
            raise ValueError("Select a Claude profile first.")
        launch_command(profile)
        options["env"] = dict(os.environ, CLAUDE_CONFIG_DIR=str(profile.home))
    return [native] + (["--model", model] if model else []), options


def installed_models():
    conn = http.client.HTTPConnection("127.0.0.1", OLLAMA_PORT, timeout=2)

    def request(path, body=None):
        conn.request("POST" if body else "GET", "/api/" + path, body,
                     {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("Ollama request failed")
        data = json.loads(response.read(2 ** 20))
        if not isinstance(data, dict):
            raise ValueError("Invalid Ollama reply")
        return data

    found = {}
    try:
        for entry in request("tags")["models"]:
            if not isinstance(entry, dict) or entry.get("remote_host") or entry.get("remote_model"):
                continue
            name = entry.get("name")
            if not isinstance(name, str) or name.endswith((":cloud", "-cloud")):
                continue
            spec = "ollama:" + name
            try:
                parse(spec)
            except ValueError:
                continue
            info = request("show", json.dumps({"model": name}))
            if "completion" in info.get("capabilities", []) and not info.get("remote_model"):
                found[spec] = "Installed   " + name
        return found
    finally:
        conn.close()


class Models(ModalScreen):
    BINDINGS = [("escape", "cancel", "Back"), ("f5", "discover", "Scan Ollama")]
    DEFAULT_CSS = """
    Models { background: $surface; }
    Models OptionList { height: 1fr; }
    Models Static { height: auto; }
    """

    def compose(self):
        yield Static("Models   |   Hosted clients may send project data and charge usage.\n"
                     "Ollama downloads missing weights. Local presets are chat only.")
        self.choices = PRESETS.copy()
        yield OptionList(*self.choices.values())
        yield Input(placeholder="Tab for custom ID, e.g. opencode:provider/model or ollama:name")
        yield Static("F5 scan local Ollama   |   Enter launch   |   Esc return", id="feedback")
        yield Footer()

    @work(exclusive=True)
    async def action_discover(self):
        feedback = self.query_one("#feedback", Static)
        feedback.update("Checking local Ollama...")
        try:
            found = await asyncio.to_thread(installed_models)
        except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException):
            feedback.update(f"Cannot scan Ollama. Start Ollama on port {OLLAMA_PORT} and retry F5.")
            return
        options = self.query_one(OptionList)
        self.choices = found | {k: v for k, v in PRESETS.items() if k not in found}
        options.clear_options().add_options(list(self.choices.values()))
        options.highlighted = 0
        options.focus()
        feedback.update(f"{len(found)} installed Ollama chat models   |   F5 rescan")

    def action_cancel(self):
        self.dismiss()

    def choose(self, spec):
        try:
            model_command(spec, self.app.profile)
        except (ValueError, OSError) as exc:
            self.query_one("#feedback", Static).update(str(exc))
            return
        self.dismiss(spec)

    def on_input_changed(self, event):
        event.stop()

    def on_input_submitted(self, event):
        event.stop()
        self.choose(event.value.strip())

    def on_option_list_option_selected(self, event):
        event.stop()
        self.choose(tuple(self.choices)[event.option_index])

