"""Browse project MCP and local Claude metadata without fetching or loading extensions."""
from itertools import islice
import json
from pathlib import Path
import stat
import tomllib
from dataclasses import dataclass
from urllib.parse import urlsplit

from rich.text import Text
from textual.containers import VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Footer, Header, Input, OptionList, Static


def manifest(path):
    try:
        with path.open("rb") as stream:
            value = json.loads(stream.read(4 * 1024 * 1024))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError, RecursionError):
        return {}


def clean(value):
    if not isinstance(value, str):
        return ""
    return "".join(c for c in " ".join(value.split())[:160] if c.isprintable())


@dataclass(frozen=True)
class Entry:
    kind: str
    name: str
    detail: str = ""
    source: str = ""
    components: tuple[str, ...] = ()
    version: str = ""

    def preview(self):
        title = Text(self.name, style="bold")
        title.append(f"\n{self.kind}    {self.version}\n", style="dim")
        if self.detail:
            title.append(f"\n{self.detail}\n")
        title.append("\nSource\n", style="bold")
        title.append(self.source or "Unavailable in the local catalog")
        if self.kind == "MCP":
            title.append("\n\nProject declaration only. Connection and trust have not been checked.")
            return title
        title.append("\n\nDeclared components\n", style="bold")
        title.append(", ".join(self.components) or "No component details in the listing")
        title.append("\n\nListings can omit capabilities. Review the plugin code before granting access.",
                     style="italic")
        return title


COMPONENTS = {
    "commands": "Commands", "agents": "Agents", "skills": "Skills",
    "hooks": "Hooks", "mcpServers": "MCP servers", "lspServers": "Language servers",
    "outputStyles": "Output styles", "userConfig": "User settings",
    "permissions": "Permission rules",
}


def source_label(source):
    """Never follow paths, execute commands or display arbitrary source fields."""
    if isinstance(source, str):
        return clean(source) if source.startswith("./") else ""
    if not isinstance(source, dict):
        return ""
    kind = clean(source.get("source"))
    if source.get("command"):
        return "Command-based source (command hidden)"
    address = source.get("url")
    if isinstance(address, str):
        try:
            parsed = urlsplit(address)
            if parsed.scheme in ("https", "http", "ssh") and parsed.hostname:
                return clean(f"{parsed.scheme}://{parsed.hostname}{parsed.path}")
        except ValueError:
            pass
    if kind == "github":
        repo = clean(source.get("repo"))
        if repo.count("/") == 1 and all(c.isalnum() or c in "-._/" for c in repo):
            return f"github.com/{repo}"
    return kind


def project_servers(root):
    """Read bounded, static project metadata. Never expand settings or run a client."""
    entries = []
    for client, relative, key in (
        ("Claude", ".mcp.json", "mcpServers"),
        ("Codex", ".codex/config.toml", "mcp_servers"),
        ("OpenCode", "opencode.json", "mcp"),
    ):
        path = root / relative
        try:
            if path.parent != root and not plain_path(path.parent, stat.S_ISDIR):
                continue
            if not plain_path(path, stat.S_ISREG):
                continue
            with path.open("rb") as stream:
                raw = stream.read(256 * 1024 + 1)
            if len(raw) > 256 * 1024:
                continue
            text = raw.decode("utf-8-sig")
            config = tomllib.loads(text) if path.suffix == ".toml" else json.loads(text)
        except (OSError, ValueError, RecursionError, OverflowError):
            continue
        servers = config.get(key) if isinstance(config, dict) else None
        if not isinstance(servers, dict):
            continue
        for name, settings in islice(servers.items(), 100):
            if not isinstance(settings, dict) or not clean(name):
                continue
            kind = settings.get("type")
            if kind in ("remote", "http", "sse") or "url" in settings:
                transport = "SSE" if kind == "sse" else "Remote"
            elif kind in ("local", "stdio") or "command" in settings:
                transport = "stdio"
            else:
                transport = "Unknown transport"
            state = "disabled" if settings.get("enabled") is False else "declared"
            entries.append(Entry("MCP", clean(name), f"{client} / {transport} / {state}", relative))
    return entries


def plain_path(path, matches):
    info = path.lstat()
    return matches(info.st_mode) and not (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def inventory(home):
    rows = []
    for skill in sorted((home / "skills").glob("*/SKILL.md")):
        if skill.is_file():
            rows.append(Entry("Skill", clean(skill.parent.name), "Personal",
                              clean(str(skill.relative_to(home))), ("Skill",)))
    plugins = home / "plugins"
    installed = manifest(plugins / "installed_plugins.json").get("plugins", {})
    known = manifest(plugins / "known_marketplaces.json")
    catalog = []
    for file in sorted((plugins / "marketplaces").glob("*/.claude-plugin/marketplace.json")):
        data = manifest(file)
        source = clean(data.get("name")) or file.parents[1].name
        known.setdefault(source, {})
        items = data.get("plugins")
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict) and (name := clean(item.get("name"))):
                    catalog.append(Entry(
                        "Plugin", name + "@" + source, clean(item.get("description")),
                        source_label(item.get("source")),
                        tuple(label for key, label in COMPONENTS.items() if item.get(key)),
                        clean(item.get("version")),
                    ))
    if isinstance(installed, dict):
        rows.extend(Entry("Installed", clean(name), source="Local installation record")
                    for name in sorted(installed))
    for name, record in sorted(known.items()):
        source = source_label(record.get("source")) if isinstance(record, dict) else ""
        rows.append(Entry("Marketplace", clean(name), source=source))
    return rows + catalog


class Preview(ModalScreen):
    BINDINGS = [("escape", "dismiss", "Back")]
    TITLE = "Library · Details"

    def __init__(self, entry):
        super().__init__()
        self.entry = entry

    def compose(self):
        yield Header()
        with VerticalScroll():
            yield Static(self.entry.preview())
        yield Footer()

    def action_dismiss(self):
        self.dismiss()


class Library(ModalScreen):
    TITLE = "Library / MCP, skills and marketplaces"
    BINDINGS = [("escape", "dismiss", "Back")]

    def compose(self):
        self.items = project_servers(Path.cwd()) + inventory(self.app.profile.home)
        yield Header()
        yield Input(placeholder="Search MCP servers, skills, plugins and marketplaces")
        yield Static(markup=False)
        yield OptionList()
        yield Footer()

    def on_mount(self):
        self.query_one(Input).focus()
        self.on_input_changed()

    def on_input_changed(self):
        query = self.query_one(Input).value.casefold().strip()
        options = self.query_one(OptionList)
        options.clear_options()
        self.results = []
        labels = []
        for item in self.items:
            if query in f"{item.kind} {item.name} {item.detail} {item.source}".casefold():
                self.results.append(item)
                label = Text(f"{item.kind}  ", style="dim")
                label.append(item.name, style="bold")
                if item.detail:
                    label.append("\n" + item.detail)
                labels.append(label)
        options.add_options(labels)
        if labels:
            options.highlighted = 0
        self.query_one(Static).update(
            f"{self.app.profile.home.name}   {options.option_count} results   Tab Browse · Enter Details"
        )

    def on_input_submitted(self, event):
        event.stop()
        self.query_one(OptionList).focus()

    def on_option_list_option_selected(self, event):
        event.stop()
        self.app.push_screen(Preview(self.results[event.option_index]))

    def action_dismiss(self):
        self.dismiss()
