"""Browse local Claude metadata without fetching or loading extensions."""
import json

from rich.text import Text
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


def inventory(home):
    rows = []
    for skill in sorted((home / "skills").glob("*/SKILL.md")):
        if skill.is_file():
            rows.append(("Skill", skill.parent.name, "Personal"))
    plugins = home / "plugins"
    installed = manifest(plugins / "installed_plugins.json").get("plugins", {})
    if isinstance(installed, dict):
        rows.extend(("Installed", clean(name), "") for name in sorted(installed))
    known = set(manifest(plugins / "known_marketplaces.json"))
    catalog = []
    for file in sorted((plugins / "marketplaces").glob("*/.claude-plugin/marketplace.json")):
        data = manifest(file)
        source = clean(data.get("name")) or file.parents[1].name
        known.add(source)
        items = data.get("plugins")
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict) and (name := clean(item.get("name"))):
                    catalog.append(("Plugin", name + "@" + source, clean(item.get("description"))))
    rows.extend(("Marketplace", clean(name), "") for name in sorted(known))
    return rows + catalog


class Library(ModalScreen):
    TITLE = "Skills & marketplaces"
    BINDINGS = [("escape", "dismiss", "Back")]

    def compose(self):
        self.items = inventory(self.app.profile.home)
        yield Header()
        yield Input(placeholder="Search skills, installed plugins and local marketplaces")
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
        for kind, name, detail in self.items:
            if query in f"{kind} {name} {detail}".casefold():
                label = Text(f"{kind}  ", style="dim")
                label.append(name, style="bold")
                if detail:
                    label.append("\n" + detail)
                options.add_option(label)
        self.query_one(Static).update(
            f"{self.app.profile.home.name}   {options.option_count} results   Read only · Tab to browse"
        )

    def on_option_list_option_selected(self, event):
        event.stop()

    def action_dismiss(self):
        self.dismiss()
