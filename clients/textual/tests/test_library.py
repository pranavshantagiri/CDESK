from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.widgets import Input, OptionList
from cdesk.__main__ import Picker
from cdesk.library import Library, Preview, inventory, source_label
from cdesk.sessions import Profile


class LibraryTest(IsolatedAsyncioTestCase):
    async def test_project_servers_are_declarations_only(self):
        from contextlib import chdir
        from cdesk.library import project_servers
        with TemporaryDirectory() as tmp, chdir(tmp):
            home = Path(tmp)
            (home / ".mcp.json").write_text('{"mcpServers":{"demo":{"command":"secret","args":["secret"]}}}')
            (home / ".codex").mkdir()
            (home / ".codex/config.toml").write_text("[mcp_servers.data]\nurl='https://secret'\nenabled=false")
            (home / "opencode.json").write_text('{"mcp":{"ops":{"type":"remote","headers":{"key":"secret"}}}}')
            rows = project_servers(home)
            self.assertEqual([r.name for r in rows], ["demo", "data", "ops"])
            self.assertIn("disabled", rows[1].detail)
            self.assertNotIn("secret", "".join(r.preview().plain for r in rows))
            with patch("cdesk.__main__.active_profile", return_value=Profile(home, None)):
                app = Picker()
                async with app.run_test() as pilot:
                    await pilot.press("f4", "m", "c", "p", "enter", "enter")
                    self.assertIsInstance(app.screen, Preview)
                    self.assertIn("stdio", app.screen.entry.detail)

    def test_skip_invalid_oversize_and_reparse_points(self):
        from cdesk.library import project_servers
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / ".mcp.json"
            for raw in ("broken", "[]", '{"mcpServers":[]}', '{"mcpServers":{"demo":{}}}' + " " * 262144):
                path.write_text(raw)
                self.assertEqual(project_servers(root), [])
            path.write_text('{"mcpServers":{"demo":{"command":"hidden"}}}')
            import stat
            from types import SimpleNamespace
            info = SimpleNamespace(st_mode=stat.S_IFREG, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
            with patch.object(Path, "lstat", return_value=info), patch.object(Path, "open") as opened:
                self.assertEqual(project_servers(root), [])
                opened.assert_not_called()
            with patch("cdesk.library.plain_path", return_value=False):
                self.assertEqual(project_servers(root), [])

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
