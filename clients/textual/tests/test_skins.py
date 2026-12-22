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

class SceneTests(IsolatedAsyncioTestCase):
    def test_identity_and_contrast(self):
        from cdesk.scenery import artwork, banner
        from cdesk.skins import SKINS

        def luminance(color):
            def linear(i):
                v = int(color[i:i+2], 16) / 255
                return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055)**2.4
            return sum(linear(i)*weight for i, weight in zip((1, 3, 5), (.2126, .7152, .0722)))

        self.assertEqual(len({banner(s.name, 90).plain for s in SKINS}), len(SKINS))
        for skin in SKINS:
            for tone in artwork(skin.name)[1]:
                for base in (skin.background, skin.surface):
                    lo, hi = sorted((luminance(tone), luminance(base)))
                    self.assertGreaterEqual((hi + .05)/(lo + .05), 4.5, (skin.name, tone, base))

    async def test_wildflowers_resize_and_navigation(self):
        with patch("cdesk.__main__.load_skin", return_value="Forest"), patch("cdesk.__main__.recent", return_value=[]):
            app = Picker()
            async with app.run_test(size=(100, 32)) as pilot:
                def screen():
                    return "\n".join(s.text for s in app.screen._compositor.render_strips())
                self.assertIn("(@)", screen())
                self.assertNotIn("#a7a0ff", app.export_screenshot().lower())
                self.assertIn("Recent projects   Alt+2", screen())
                await pilot.resize_terminal(52, 18)
                await pilot.pause()
                self.assertIn("GitHub", screen())
                self.assertNotIn("(@)", screen())

    async def test_tokyo_layers_preserve_buttons(self):
        from cdesk.scenery import skyline
        from cdesk.skins import SKINS
        self.assertEqual(SKINS[0].background, "#000000")
        for theme in SKINS:
            rows = skyline(theme.name, 81, theme.background)
            self.assertEqual([r.cell_len for r in rows], [81]*4)
            self.assertEqual(len(set(r.style for r in rows)), 4)
        with patch("cdesk.__main__.load_skin", return_value=SKINS[0].name), patch(
                "cdesk.__main__.recent", return_value=[]):
            app = Picker()
            async with app.run_test(size=(84, 30)) as pilot:
                for size in [(84, 30), (112, 34), (150, 36)]:
                    await pilot.resize_terminal(*size)
                    await pilot.pause()
                    rows = [row.text for row in app.screen._compositor.render_strips()]
                    self.assertTrue(any("Neon Tokyo" in row for row in rows))
                    self.assertTrue(any(all(f"Alt+{n}" in row for n in (1, 2, 3)) for row in rows))
