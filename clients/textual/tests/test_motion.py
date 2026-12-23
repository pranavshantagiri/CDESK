from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from rich.cells import cell_len
from textual.widgets import Input

from cdesk.__main__ import Picker
from cdesk.motion import EFFECTS, FRAMES, Matches, particles


class MotionTests(IsolatedAsyncioTestCase):
    def test_depth_and_bounds(self):
        def scene(frame, effect, width=110):
            return particles(width, 25, frame, "Tokyo Night Storm", effect, "#000000")

        self.assertFalse(scene(1, "Off"))
        self.assertFalse(scene(1, "Auto", 8))
        self.assertEqual(scene(2, "Auto"), scene(2, "Snow"))
        for effect in EFFECTS[:-1]:
            self.assertNotEqual(scene(5, effect), scene(11, effect))
            for y, row in scene(7, effect).items():
                self.assertIn(y, range(25))
                for x, (glyph, _) in row.items():
                    self.assertIn(x, range(110))
                    self.assertEqual(cell_len(glyph), 1)

    async def test_motion_preserves_links_and_stops(self):
        with patch("cdesk.__main__.recent", return_value=[]):
            app = Picker()
            app.motion, app.animation_level, app.effect = True, "full", "Snow"
            async with app.run_test(size=(150, 34)) as pilot:
                await pilot.pause(.35)
                welcome = app.query_one("#welcome")
                self.assertTrue(welcome.points)
                self.assertTrue(all(w.points for w in app.query(".gutter")))
                self.assertIn("Start an agent", welcome.render_line(0).text)
                self.assertTrue(any(welcome.render_line(i).text.strip()
                                    for i in range(3, welcome.size.height)))
                self.assertFalse(app.query_one(Matches).points)
                app.sky_frame = FRAMES
                app.advance_sky()
                self.assertFalse(welcome.points)
                await pilot.pause(.32)
                self.assertEqual(app.sky_frame, FRAMES + 1)
                app.start_sky()
                app.query_one(Input).value = "test"
                app.advance_sky()
                self.assertFalse(welcome.points)

    async def test_scene_preferences(self):
        with TemporaryDirectory() as tmp, patch("cdesk.skins.preference",
                return_value=Path(tmp) / "skin.txt"), patch("cdesk.__main__.recent", return_value=[]):
            app = Picker()
            app.animation_level = "full"
            async with app.run_test() as pilot:
                await pilot.press("f2", "a", "escape")
                self.assertEqual(app.effect, "Auto")
                await pilot.press("f2", "a", "a", "enter")
                self.assertEqual(Picker().effect, "Fireflies")
                await pilot.press("f2", "m", "enter")
                self.assertFalse(Picker().motion)
                self.assertFalse(app.query_one("#welcome").points)
