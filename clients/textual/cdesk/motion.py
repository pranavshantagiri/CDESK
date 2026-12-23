"""Small, deterministic Home effects. No frame assets or background worker."""
from rich.segment import Segment
from rich.style import Style
from textual.color import Color
from textual.strip import Strip
from textual.widgets import OptionList, Static

from .scenery import artwork

THEMES = {"Tokyo": "Snow", "Forest": "Fireflies", "Ember": "Sparks", "Paper": "Rain"}
EFFECTS = ("Auto", *THEMES.values(), "Off")
FRAMES = 64


def reveal(panel):
    app = panel.app
    if getattr(app, "motion", False) and app.animation_level == "full":
        panel.styles.opacity = 0.72
        panel.styles.animate("opacity", 1.0, duration=0.14, easing="out_cubic")


def particles(width, height, frame, theme, effect, background, plane=0):
    """Return sparse rows of single-cell points in three depth planes."""
    if width < 12 or height < 2 or effect == "Off":
        return {}
    name, accents, _ = artwork(theme)
    if effect == "Auto":
        effect = THEMES[name]
    base = Color.parse(background)
    fade = min(1, (frame + 1) / 4, (FRAMES - frame) / 8)
    styles = [Style(color=base.blend(Color.parse(color), alpha * fade).hex,
                    bgcolor=background) for color, alpha in
              zip((accents[3], accents[0], accents[2], accents[1]), (.33, .52, .80, .64))]
    rows = {}
    for i in range(min(48, 2 + width * height // 94)):
        seed = ((i + 11 + plane * 53) * 2654435761) & 0xffffffff
        seed ^= seed >> 16
        depth = i % 3
        x = seed % width
        y = (seed >> 12) % height
        t = frame + i * 7
        step = t // (5 - depth)
        if effect == "Fireflies":
            x += (0, 1, 1, 0, -1, -1)[step % 6]
            y += (0, -1, 0, 1)[(t // 7) % 4]
            depth = (0, 0, 1, 2, 1, 0)[(t // 3) % 6]
            glyph = ("·", "•", "✦")[depth]
        elif effect == "Sparks":
            y -= step
            x += (step + i) // 3
            glyph = ("·", "'", "⁺")[depth]
            depth = 3 if t % 7 < 2 else 2
        elif effect == "Rain":
            y += t // (1 + i % 2)
            x -= t // 3
            glyph = ("╱", "│", "╵")[depth]
            depth = i % 2
        else:
            y += step
            x += (0, 1, 1, 0, -1, -1)[(t // 6) % 6]
            glyph = (".", "·", "✳" if t % 12 < 4 else "*")[depth]
        rows.setdefault(y % height, {})[x % width] = (glyph, styles[depth])
    return rows


class Sky:
    points = None

    def render_line(self, y):
        line = super().render_line(y)
        if not self.points or y not in self.points or line.text.strip():
            return line
        segments = []
        start = 0
        for x, (glyph, style) in sorted(self.points[y].items()):
            if x >= line.cell_length:
                break
            segments.extend(line.crop(start, x))
            segments.append(Segment(glyph, style))
            start = x + 1
        segments.extend(line.crop(start))
        return Strip(segments, line.cell_length)


class Matches(Sky, OptionList):
    pass


class Welcome(Sky, Static):
    pass
