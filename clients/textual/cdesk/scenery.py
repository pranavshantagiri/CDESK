"""Palette roles and one small, signature above the search line."""
from rich.text import Text

SCENES = {
    "Tokyo Night Storm": ("Tokyo", ("#51dcff", "#fa86b8", "#fbd389", "#b7a6ff"), "\u2582\u2585\u2583\u2587\u2584"),
    "Forest": ("Forest", ("#8adbb3", "#ff9fb9", "#f7d677", "#a2c7e3"), "\u2571\u2572\u2571\u2572"),
    "Ember": ("Ember", ("#ffb269", "#ff819c", "#ffea89", "#87dfed"), "\u28c0\u28e4\u28fe\u28f7\u28c4"),
    "Paper": ("Paper", ("#134c96", "#a42860", "#875000", "#006556"), "\u25a0\u25a1\u25a0"),
}


def artwork(name):
    return SCENES.get(name, SCENES["Tokyo Night Storm"])


def signature(name, highlight=None):
    _, colors, mark = artwork(name)
    result = Text(no_wrap=True)
    for i, ch in enumerate(mark):
        tone = colors[i % len(colors)]
        if highlight is not None:
            if i == highlight:
                tone = "bold " + colors[(i + 2) % len(colors)]
            elif i > highlight:
                tone = "dim " + tone
        result.append(ch, style=tone)
    result.append("  CDESK", style="bold")
    return result
