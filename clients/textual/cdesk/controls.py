"""Picker commands and optional per-user shortcuts."""
from pathlib import Path
import tomllib

from textual.app import SystemCommand
from textual.binding import Binding


# Binding IDs double as the only allowed keys in the user's shortcuts file.
COMMANDS = (
    Binding("ctrl+t", "flights", "Recorder", id="flights", show=False,
            tooltip="Flight Recorder: record or inspect a session"),
    Binding("f11", "trees", "Worktrees", id="trees", show=False,
            tooltip="Manage isolated Git worktrees in the launch directory"),
    Binding("f1", "models", "Models", id="models", tooltip="Launch a local or hosted model"),
    Binding("ctrl+g", "review", "Review", id="review", show=False,
            tooltip="Review Git changes in the selected workspace"),
    Binding("f8", "workstation", "Workstation", id="workstation", tooltip="Open the agent workstation"),
    Binding("f7", "terminals", "Terminals", id="terminals", tooltip="Attach or start a persistent terminal"),
    Binding("f3", "accounts", "Accounts", id="accounts", tooltip="Switch Claude accounts and profiles"),
    Binding("f6", "messages", "Messages", id="messages", tooltip="Search conversation messages"),
    Binding("ctrl+n", "new", "New", id="new", tooltip="Start a new Claude chat"),
    Binding("ctrl+f", "search", "Search", id="search", tooltip="Focus the session filter"),
    Binding("f5", "reload", "Refresh", id="reload", tooltip="Refresh recent sessions"),
    Binding("f2", "skins", "Skins", id="skins", tooltip="Preview and choose a skin"),
    Binding("f4", "library", "Library", id="library", tooltip="Browse skills, plugins and marketplaces"),
    Binding("f9", "studio", "Studio", id="studio", tooltip="Watch and steer Agent Studio workers"),
)

# Avoid collisions with typing, editing, navigation, Ctrl+P and Ctrl+Q.
KEYS = {f"f{n}" for n in range(1, 13)} | {f"ctrl+{c}" for c in "bfgnorst"}


def shortcuts():
    path = Path.home() / ".cdesk" / "shortcuts.toml"
    try:
        settings = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return {}
    defaults = {command.id: command.key for command in COMMANDS}
    if settings.keys() - defaults.keys():
        raise ValueError("Unknown picker action")
    if not all(isinstance(key, str) and key in KEYS for key in settings.values()):
        raise ValueError("Unsupported shortcut")
    if len(set((defaults | settings).values())) != len(defaults):
        raise ValueError("Duplicate shortcut")
    return settings


def commands(app):
    for binding in COMMANDS:
        key = app.shortcuts.get(binding.id, binding.key)
        yield SystemCommand(
            binding.tooltip,
            f"{key.upper()}   {binding.description}",
            getattr(app, f"action_{binding.action}"),
        )
