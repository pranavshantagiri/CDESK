"""Hand-drawn terminal scenery. One printable ASCII character per cell."""
from rich.text import Text

# Highlight characters are assigned per scene. Geometry stays readable without color.
SCENES = {
    "Tokyo Night Storm": (
        "Midnight relay", ("#81ddff", "#ff97ce", "#ffe38c", "#a7a0ff"),
        (".  +    .    *", "  .    )   .  ", "__/|___||_///_"),
    ),
    "Forest": (
        "Wildflower trail", ("#78edc0", "#ff91c9", "#ffe267", "#99deff"),
        (" (@)   *   (o) ", "  |/  (o)  \\|  ", "_\\|_\\_/|\\___|/_"),
    ),
    "Ember": (
        "Campfire watch", ("#ffb269", "#ff819c", "#ffea89", "#87dfed"),
        ("   .   *    .  ", "  /\\    )  +   ", "_/++\\_((^))____"),
    ),
    "Paper": (
        "The print shop", ("#134c96", "#a42860", "#875000", "#006556"),
        ("   __  __   +  ", "  / / / /  __  ", "_/_/_/_/__/__/_"),
    ),
}
PIP = (" /\\_/\\ ", "( o.o )", " > ^ < ")
ICONS = (
    ("  ___      ", " /   |____ ", "|  _____ / ", "|_/_____/  "),
    ("  .---.   ", " /  |  \\  ", "<   '-- | ", "  '---'   "),
    (" o     o ", " |    /  ", " |---'   ", " o       "),
)


def artwork(name):
    return SCENES.get(name, SCENES["Tokyo Night Storm"])


def paint(line, colors):
    out = Text(no_wrap=True, overflow="crop")
    for ch in line:
        index = 1 if ch in "@()^" else 2 if ch in "*+o" else 3 if ch in "._" else 0
        out.append(ch, style=colors[index])
    return out


def banner(name, width):
    title, colors, scene = artwork(name)
    if width < 63:
        return Text("CDESK   /   " + title, style="bold " + colors[0], no_wrap=True)
    result = Text()
    for i, (land, cat) in enumerate(zip(scene, PIP)):
        row = Text()
        row.append(("C D E S K", title, "Select a workspace")[i],
                   style=("bold " if not i else "") + colors[i])
        row.append(" " * max(1, width - row.cell_len - len(land) * 2 - len(cat) - 2))
        row.append_text(paint(land + " " + cat + " " + land[::-1].translate(
            str.maketrans("()/\\", ")(\\/")), colors))
        result.append_text(row)
        if i != 2:
            result.append("\n")
    return result


def tile(name, number, title):
    _, colors, _ = artwork(name)
    tone = colors[number - 1]
    result = Text()
    for i, line in enumerate(ICONS[number - 1]):
        if i == 0:
            # Distinct glyphs also invalidate Textual's plain-label cache on skin changes.
            motif = ("*", "(@)", "^", "//")[list(SCENES).index(name) if name in SCENES else 0]
            result.append(motif + " ", style=colors[1])
            result.append(line, style=tone)
            result.append(" " + motif + "\n", style=colors[2])
        else:
            result.append(line + "\n", style=tone)
    result.append(title, style="bold " + tone)
    result.append(f"   Alt+{number}", style=colors[3])
    return result
