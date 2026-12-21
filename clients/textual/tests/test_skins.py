from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.widgets import Input

from cdesk.__main__ import Picker
from cdesk.skins import Skins, load_skin


class SkinTest(IsolatedAsyncioTestCase):
    async def test_preview_cancel_save_and_reopen(self):
        with TemporaryDirectory() as tmp, patch("cdesk.__main__.recent", return_value=[]):
            path = Path(tmp) / "prefs" / "skin.txt"
            with patch("cdesk.skins.preference", return_value=path):
                app = Picker()
                async with app.run_test() as pilot:
                    self.assertEqual(app.theme, "Tokyo Night Storm")
                    await pilot.press("x", "f2", "down")
                    self.assertIsInstance(app.screen, Skins)
                    self.assertEqual(app.theme, "Forest")
                    await pilot.press("escape")
                    self.assertEqual(app.theme, "Tokyo Night Storm")
                    self.assertFalse(path.exists())
                    await pilot.press("f2", "down", "down", "enter")
                    self.assertEqual(app.query_one(Input).value, "x")
                    self.assertEqual(load_skin(), "Ember")
                second = Picker()
                async with second.run_test() as pilot:
                    await pilot.press("f2")
                    self.assertEqual(second.theme, "Ember")
                    await pilot.press("escape")
                path.write_text("unknown")
                self.assertEqual(load_skin(), "Tokyo Night Storm")


class ColorTests(IsolatedAsyncioTestCase):
    async def test_color_override_is_local_reversible_and_persistent(self):
        import os
        from textual.filter import Monochrome
        from cdesk.skins import ColorApp, SKINS

        class Fixture(ColorApp):
            def on_mount(self):
                for skin in SKINS:
                    self.register_theme(skin)
                self.theme = load_skin()
                self.push_screen(Skins())

        with TemporaryDirectory() as tmp, patch.dict(os.environ, NO_COLOR="1"):
            path = Path(tmp) / "skin.txt"
            with patch("cdesk.skins.preference", return_value=path):
                app = Fixture()
                async with app.run_test(size=(38, 14)) as pilot:
                    self.assertTrue(any(isinstance(f, Monochrome) for f in app.get_line_filters()))
                    await pilot.press("c")
                    self.assertFalse(any(isinstance(f, Monochrome) for f in app.get_line_filters()))
                    await pilot.press("escape")
                    self.assertTrue(app.no_color)
                    self.assertFalse(path.exists())
                    app.push_screen(Skins())
                    await pilot.pause()
                    await pilot.press("c", "down", "enter")
                    self.assertEqual(load_skin(), "Forest")
                    self.assertEqual(os.environ["NO_COLOR"], "1")
                self.assertFalse(Fixture().no_color)
