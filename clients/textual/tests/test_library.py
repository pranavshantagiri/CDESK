from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.widgets import Input, OptionList
from cdesk.__main__ import Picker
from cdesk.library import Library, Preview, inventory, source_label
from cdesk.sessions import Profile


class LibraryTest(IsolatedAsyncioTestCase):
    def test_source_preview_hides_credentials_and_commands(self):
        self.assertEqual(source_label({"url": "https://a:b@example.org/demo?token=x#f"}),
                         "https://example.org/demo")
        self.assertEqual(source_label({"url": "https://["}), "")
        self.assertNotIn("secret", source_label({"command": "echo secret"}))
        self.assertEqual(source_label({"source": "github", "repo": "demo/lint"}),
                         "github.com/demo/lint")

    async def test_filter_and_return(self):
        with TemporaryDirectory() as tmp:
            home = Path(tmp)
            skill = home / "skills" / "demo" / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.touch()
            market = home / "plugins/marketplaces/shop/.claude-plugin/marketplace.json"
            market.parent.mkdir(parents=True)
            market.write_text('{"plugins":[{"name":"lint","source":"./plugins/lint",'
                              '"hooks":{"command":"sensitive"},"version":"1.2",'
                              '"mcpServers":{"demo":{"env":{"secret":"sensitive"}}}},null]}')
            (home / "plugins/installed_plugins.json").write_text("broken")
            self.assertEqual(len(inventory(home)), 3)
            with patch("cdesk.__main__.active_profile", return_value=Profile(home, None)):
                app = Picker()
                async with app.run_test() as pilot:
                    await pilot.press("x", "f4", "l", "i", "n", "t", "enter")
                    self.assertIsInstance(app.screen, Library)
                    self.assertEqual(app.screen.query_one(OptionList).option_count, 1)
                    await pilot.press("enter")
                    self.assertIsInstance(app.screen, Preview)
                    detail = app.screen.entry.preview().plain
                    self.assertIn("lint@shop", detail)
                    self.assertIn("./plugins/lint", detail)
                    self.assertIn("Hooks, MCP servers", detail)
                    self.assertIn("1.2", detail)
                    self.assertNotIn("sensitive", detail)
                    await pilot.press("escape")
                    self.assertIsInstance(app.screen, Library)
                    self.assertEqual(app.screen.query_one(Input).value, "lint")
                    await pilot.press("escape")
                    self.assertEqual(app.query_one(Input).value, "x")
