from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.widgets import Input, OptionList
from cdesk.__main__ import Picker
from cdesk.library import Library, inventory
from cdesk.sessions import Profile


class LibraryTest(IsolatedAsyncioTestCase):
    async def test_filter_and_return(self):
        with TemporaryDirectory() as tmp:
            home = Path(tmp)
            skill = home / "skills" / "demo" / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.touch()
            market = home / "plugins/marketplaces/shop/.claude-plugin/marketplace.json"
            market.parent.mkdir(parents=True)
            market.write_text('{"plugins":[{"name":"lint"},null]}')
            (home / "plugins/installed_plugins.json").write_text("broken")
            self.assertEqual(len(inventory(home)), 3)
            with patch("cdesk.__main__.active_profile", return_value=Profile(home, None)):
                app = Picker()
                async with app.run_test() as pilot:
                    await pilot.press("x", "f4", "l", "i", "n", "t", "enter")
                    self.assertIsInstance(app.screen, Library)
                    self.assertEqual(app.screen.query_one(OptionList).option_count, 1)
                    await pilot.press("escape")
                    self.assertEqual(app.query_one(Input).value, "x")
