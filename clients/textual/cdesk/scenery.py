"""Hand-drawn terminal scenery. One printable ASCII character per cell."""
from rich.text import Text
from textual.color import Color

# Highlight characters are assigned per scene. Geometry stays readable without color.
SCENES = {
    "Tokyo Night Storm": (
        "Neon Tokyo", ("#31f6ff", "#ff54ba", "#ffe773", "#ac91ff"),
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


# These repeating silhouettes are painted only on unused cells. Blending the
# ink with the theme background works on terminals without alpha compositing.
LAYERS = {
    "Tokyo Night Storm": (
        r"    |    .      +     /\     .     |      ",
        r"  _|||_   __     _   /==\   __   _|:|_  _ ",
        r"_|:|:|:|_|[]|___|:|_/|::|\_|::|_|:|:|:||:|",
        r"_|_|:|_|_|__|_[]|_|/_|__|_\|__|_|_|:|_||_|",
    ),
    "Forest": (
        r"       .      /\        +    /\       . ",
        r"   /\      /\/  \  /\       /  \   /\   ",
        r"  /  \   _/  \  /\/  \  _  / /\ \ /  \  ",
        r"_/ || \_/ ||  \/  \|| \/ \/  ||  \ || \_",
    ),
    "Ember": (
        r"     +     .          *      .      +   ",
        r"          /\    .         /\      /\    ",
        r"    /\   /  \     /\_    /  \__  /  \   ",
        r"___/  \_/    \___/   \__/      \/    \__",
    ),
    "Paper": (
        r"   .---.       _     ____        .---.  ",
        r"  /   /|  __  /|    /   /|  ___ /   /|  ",
        r" /___/ | / /|/ |   /___/ | /  //___/ |  ",
        r" |___|/__|/ |__|___|___|/__|_/ |___|/___",
    ),
}


def skyline(name, width, base, rows=4, offset=0):
    colors = artwork(name)[1]
    scene = LAYERS.get(name, LAYERS["Tokyo Night Storm"])
    background = Color.parse(base)
    result = []
    for i, line in enumerate(scene[-rows:]):
        start = offset % len(line)
        ink = background.blend(Color.parse(colors[(3, 0, 3, 1)[i]]), .16 + .05*i)
        span = (line * (width // len(line) + 2))[start:start + width]
        result.append(Text(span, style=ink.hex, no_wrap=True))
    return result


def banner(name, width, base="#000000"):
    title, colors, scene = artwork(name)
    if width < 63:
        return Text("CDESK   /   " + title, style="bold " + colors[0], no_wrap=True)
    result = Text()
    gap = width - 18 - len(scene[0]) * 2 - len(PIP[0]) - 6
    backdrop = skyline(name, max(0, gap), base, 3)
    for i, (land, cat) in enumerate(zip(scene, PIP)):
        row = Text()
        row.append(("C D E S K", title, "Select a workspace")[i],
                   style=("bold " if not i else "") + colors[i])
        row.append(" " * (20 - row.cell_len))
        row.append_text(backdrop[i])
        row.append("  ")
        row.append_text(paint(land + " " + cat + " " + land[::-1].translate(
            str.maketrans("()/\\", ")(\\/")), colors))
        result.append_text(row)
        if i != 2:
            result.append("\n")
    return result


def tile(name, number, title, width, base):
    _, colors, _ = artwork(name)
    tone = colors[number - 1]
    result = Text()
    layers = skyline(name, width, base, offset=(number - 1) * width)
    for i, line in enumerate(ICONS[number - 1]):
        side = max(0, (width - len(line) - (8 if i == 0 else 0)) // 2 - 1)
        result.append_text(layers[i][:side])
        result.append(" ")
        if i == 0:
            # Distinct glyphs also invalidate Textual's plain-label cache on skin changes.
            motif = ("*", "(@)", "^", "//")[list(SCENES).index(name) if name in SCENES else 0]
            result.append(motif + " ", style=colors[1])
            result.append(line, style=tone)
            result.append(" " + motif, style=colors[2])
        else:
            result.append(line, style=tone)
        result.append(" ")
        result.append_text(layers[i][width - side:])
        result.append("\n")
    result.append(title, style="bold " + tone)
    result.append(f"   Alt+{number}", style=colors[3])
    return result
