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
