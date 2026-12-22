"""Render public screenshots using the real UI and synthetic project labels."""
import asyncio
from pathlib import Path
import re
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "clients/textual"))
from cdesk.__main__ import Picker
from cdesk.sessions import Profile, Session


def save(app, name):
    markup = app.export_screenshot(title="CDESK")
    markup = re.sub(r"    @font-face \{.*?\n    \}\n", "", markup, flags=re.S)
    if "cdnjs" in markup or str(Path.home()) in markup:
        raise RuntimeError("Unexpected external font or home directory in preview")
    (ROOT / "docs" / (name + ".svg")).write_text(
        "\n".join(line.rstrip() for line in markup.splitlines()) + "\n", encoding="utf8")


async def preview(theme, name):
    projects = Path("C:/Projects")
    profile = Profile(Path(".claude-work"), "claude.exe")
    sessions = [
        Session("1", projects / "atlas", "Add keyboard navigation to the map", "Sonnet"),
        Session("2", projects / "soundboard", "Find the audio buffer underrun", "Opus"),
        Session("3", projects / "garden", "Test the watering schedule", "Haiku"),
        Session("4", projects / "atlas", "Improve the map legend"),
    ]
    with (
        patch("cdesk.__main__.load_skin", return_value=theme),
        patch("cdesk.__main__.shortcuts", return_value={}),
        patch("cdesk.__main__.active_profile", return_value=profile),
        patch("cdesk.agent_menu.accounts", return_value=[profile]),
        patch("cdesk.gateways.load", return_value={}),
        patch("cdesk.__main__.recent", return_value=sessions),
    ):
        app = Picker()
        app.set_full_color(True)
        app.motion = False
        async with app.run_test(size=(100, 22)) as pilot:
            app.query_one("#location").update(str(projects))
            await pilot.pause()
            save(app, name)
            if name == "tokyo":
                await pilot.press("alt+m", "enter", "down")
                await pilot.pause()
                save(app, "agent-menu")
                await pilot.press("escape", "escape", "alt+p")
                await pilot.pause()
                save(app, "providers")


if __name__ == "__main__":
    asyncio.run(preview("Tokyo Night Storm", "tokyo"))
    asyncio.run(preview("Forest", "forest"))
