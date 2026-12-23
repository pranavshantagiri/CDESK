import os
from pathlib import Path

from rich.text import Text
from textual.app import App
from textual.filter import Monochrome, NoColor
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.theme import Theme
from textual.widgets import OptionList, Static


from .motion import EFFECTS, reveal
from .scenery import SCENES

SKINS = tuple(
    Theme(name, colors[0], accent=colors[1], secondary=colors[3], warning=colors[2],
          success=colors[0], background=background, foreground=foreground,
          surface=surface, dark=name != "Paper")
    for (name, (_, colors, _)), (background, foreground, surface) in zip(SCENES.items(), (
        ("#000000", "#e7edff", "#101122"),
        ("#0c2022", "#f5f1df", "#183336"),
        ("#281721", "#ffe9db", "#402331"),
        ("#fff8e7", "#292439", "#f0e6d4"),
    ))
)


def preference():
    return Path.home() / ".cdesk" / "skin.txt"


def _preferences():
    try:
        return preference().read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return []


class ColorApp(App):
    """Keep a CDESK color override local to this UI and leave child environments alone."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._color_filters = [f for f in self.get_line_filters()
                               if isinstance(f, (Monochrome, NoColor))]
        settings = _preferences()[1:]
        self.set_full_color("color=on" in settings)
        self.motion = "motion=off" not in settings
        self.effect = next((e for e in EFFECTS if f"effect={e}" in settings), "Auto")

    def set_full_color(self, enabled):
        self.full_color = enabled
        self.no_color = bool(os.getenv("NO_COLOR")) and not enabled
        for color_filter in self._color_filters:
            color_filter.enabled = self.no_color


def load_skin():
    try:
        name = _preferences()[0].strip()
        return next(s.name for s in SKINS if s.name == name)
    except (IndexError, StopIteration):
        return SKINS[0].name


class Skins(ModalScreen):
    BINDINGS = [("escape", "cancel", "Cancel"), ("c", "color", "Color"), ("m", "motion", "Motion"),
                ("a", "effect", "Atmosphere")]
    CSS = """
    Skins { align: center middle; }
    #palette {
        width: 50; max-width: 100%; height: auto; max-height: 100%;
        background: $background; border: round $primary; padding: 0 1;
    }
    #palette OptionList { height: 4; border: none; margin: 1 0; padding: 0; background: $background; }
    #palette OptionList > .option-list--option-highlighted {
        background: $primary; color: $background; text-style: bold;
    }
    #palette #skin-heading { color: $accent; text-style: bold; }
    #palette #skin-mode { color: $primary; }
    #palette Static { color: $foreground; margin: 0; }
    """

    def compose(self):
        self.original = self.app.theme
        self.original_color = self.app.full_color
        self.original_motion = self.app.motion
        self.original_effect = self.app.effect
        with Vertical(id="palette"):
            yield Static("Appearance   /   Skins", id="skin-heading")
            labels = []
            for skin in SKINS:
                label = Text()
                for color in SCENES[skin.name][1]:
                    label.append("\u2588\u2588", style=color)
                label.append("  " + skin.name)
                labels.append(label)
            yield OptionList(*labels)
            yield Static(self.mode_label(), id="skin-mode")
            yield Static(self.motion_label(), id="skin-motion")
            yield Static("[b]Enter[/b] Save    [b]Esc[/b] Cancel    [b]Up/Down[/b] Preview")

    def motion_label(self):
        if self.app.animation_level != "full":
            return "Motion reduced by TEXTUAL_ANIMATIONS"
        return "[b]M[/b]  Motion " + ("on" if self.app.motion else "off") + (
            "    [b]A[/b]  Scene " + self.app.effect)

    def action_effect(self):
        if self.app.animation_level == "full":
            self.app.effect = EFFECTS[(EFFECTS.index(self.app.effect) + 1) % len(EFFECTS)]
            self.query_one("#skin-motion", Static).update(self.motion_label())

    def action_motion(self):
        if self.app.animation_level == "full":
            self.app.motion = not self.app.motion
            self.query_one("#skin-motion", Static).update(self.motion_label())

    def mode_label(self):
        if self.app.full_color:
            return "[b]C[/b]  Full color enabled"
        if self.app.no_color:
            return "[b]C[/b]  Enable color   (NO_COLOR detected)"
        return "[b]C[/b]  Color follows terminal"

    def action_color(self):
        self.app.set_full_color(not self.app.full_color)
        self.query_one("#skin-mode", Static).update(self.mode_label())
        self.app.refresh_css()

    def on_mount(self):
        reveal(self.query_one("#palette"))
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
            settings = [self.app.theme]
            if self.app.full_color:
                settings.append("color=on")
            if self.app.effect != "Auto":
                settings.append("effect=" + self.app.effect)
            if not self.app.motion:
                settings.append("motion=off")
            path.write_text("\n".join(settings), encoding="utf-8")
        except OSError:
            self.notify("Skin applied for this run only. Could not save preference.")
        self.dismiss()

    def action_cancel(self):
        self.app.motion = self.original_motion
        self.app.effect = self.original_effect
        self.app.set_full_color(self.original_color)
        self.app.theme = self.original
        self.dismiss()
