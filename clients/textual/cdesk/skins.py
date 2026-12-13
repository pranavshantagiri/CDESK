from pathlib import Path

from rich.text import Text
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.theme import Theme
from textual.widgets import OptionList, Static


SKINS = (
    Theme("Tokyo Night Storm", "#7aa2f7", accent="#bb9af7", background="#24283b",
          foreground="#c0caf5", surface="#292e42"),
    Theme("Forest", "#80d9af", accent="#e4ca87", background="#10251f",
          foreground="#dcf3e7", surface="#19352c"),
    Theme("Ember", "#ffa269", accent="#ef849d", background="#291e22",
          foreground="#ffe6d4", surface="#39272b"),
    Theme("Paper", "#245297", accent="#934126", background="#faf6ed",
          foreground="#272c36", surface="#eee8dc", dark=False),
)


def preference():
    return Path.home() / ".cdesk" / "skin.txt"


def load_skin():
    try:
        name = preference().read_text(encoding="utf-8").strip()
        return next(s.name for s in SKINS if s.name == name)
    except (OSError, UnicodeError, StopIteration):
        return SKINS[0].name


class Skins(ModalScreen):
    BINDINGS = [("escape", "cancel", "Cancel")]
    CSS = """
    Skins { align: center middle; }
    #palette {
        width: 54; max-width: 96%; height: auto;
        background: $background; border: round $primary; padding: 0 1;
    }
    #palette OptionList { height: 6; border: none; margin: 0; }
    #palette Static { color: $foreground; margin: 0; }
    """

    def compose(self):
        self.original = self.app.theme
        with Vertical(id="palette"):
            yield Static("[b]Skins[/b]   /   CDESK")
            labels = []
            for skin in SKINS:
                label = Text("██", style=skin.primary)
                label.append("██", style=skin.accent)
                label.append("  " + skin.name)
                labels.append(label)
            yield OptionList(*labels)
            yield Static("↑ ↓ Preview    Enter Save    Esc Cancel")

    def on_mount(self):
        options = self.query_one(OptionList)
        options.highlighted = next((i for i, s in enumerate(SKINS)
                                    if s.name == self.original), 0)
        options.focus()

    def on_option_list_option_highlighted(self, event):
        event.stop()
        self.app.theme = SKINS[event.option_index].name

    def on_option_list_option_selected(self, event):
        event.stop()
        self.app.theme = SKINS[event.option_index].name
        try:
            path = preference()
            path.parent.mkdir(exist_ok=True)
            path.write_text(self.app.theme, encoding="utf-8")
        except OSError:
            self.notify("Skin applied for this run only. Could not save preference.")
        self.dismiss()

    def action_cancel(self):
        self.app.theme = self.original
        self.dismiss()
