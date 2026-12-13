from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.screen import ModalScreen
from textual.widgets import Input

from cdesk.__main__ import Picker
from cdesk.controls import shortcuts
from cdesk.sessions import Profile
from cdesk.skins import Skins


class ControlsTest(IsolatedAsyncioTestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.path = self.home / ".cdesk" / "shortcuts.toml"
        self.path.parent.mkdir()
        self.enterContext(patch("cdesk.controls.Path.home", return_value=self.home))
        self.enterContext(patch("cdesk.__main__.active_profile",
                                return_value=Profile(self.home, None)))

    def test_no_file_or_invalid_settings(self):
        self.assertEqual(shortcuts(), {})
        for text in ('skins="f7"', 'foo="f12"', 'new="q"', 'new=[]', '[[bad'):
            self.path.write_text(text)
            with self.assertRaises(ValueError):
                shortcuts()

    async def test_remap_and_search_palette(self):
        self.path.write_text('skins="f10"\n')
        app = Picker()
        async with app.run_test() as pilot:
            await pilot.press("z", "f2")
            self.assertNotIsInstance(app.screen, ModalScreen)
            await pilot.press("f10")
            self.assertIsInstance(app.screen, Skins)
            await pilot.press("escape", "ctrl+p", "s", "k", "i", "n")
            await pilot.pause()
            await pilot.press("enter")
            self.assertIsInstance(app.screen, Skins)
            await pilot.press("escape")
            self.assertEqual(app.query_one(Input).value, "z")

    async def test_workstation_and_cancel(self):
        class TestScreen(ModalScreen):
            def __init__(self, exe, profile):
                super().__init__()
                self.exe = exe
                self.profile = profile

        fake = SimpleNamespace(Workstation=TestScreen)
        with (patch.dict("sys.modules", {"cdesk.workstation": fake}),
              patch("cdesk.__main__.daemon_path", return_value=Path(__file__))):
            app = Picker()
            async with app.run_test() as pilot:
                await pilot.press("ctrl+p", "escape", "f8")
                self.assertIsInstance(app.screen, TestScreen)
                self.assertEqual(app.screen.profile, app.profile)
                self.assertEqual(app.screen.exe, Path(__file__))
