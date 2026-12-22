from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.widgets import Input

from cdesk.__main__ import Picker
from cdesk.agent_menu import AgentMenu, cached_codex
from cdesk.sessions import Profile
from cdesk.workstation import Workstation


class MenuTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.a = Profile(Path(".claude-a"), "claude.exe")
        self.b = Profile(Path(".claude-b"), "claude.exe", True)
        patches = {
            "__main__.active_profile": self.a, "__main__.recent": [],
            "__main__.daemon_path": Path(__file__), "workstation.hosts": [],
            "agent_menu.accounts": [self.a, self.b], "agent_menu.model_command": None,
            "terminal_view.TerminalView.follow": None,
        }
        for name, result in patches.items():
            self.enterContext(patch("cdesk." + name, return_value=result))
        self.start = self.enterContext(patch("cdesk.workstation.start_host", side_effect=["11", "22"]))

    async def test_launch_two_profiles_switch_and_change_model(self):
        app = Picker()
        async with app.run_test(size=(108, 30)) as pilot:
            await pilot.press("alt+m", "down", "enter", "down", "enter")
            await app.workers.wait_for_complete()
            desk = app.screen
            self.assertIsInstance(desk, Workstation)
            self.start.assert_called_once_with(desk.exe, ("model", "claude:sonnet"), self.b)
            self.assertEqual(app.profile, self.a)
            self.assertEqual(desk.current, "11")
            await pilot.click("#agent-switch")
            await pilot.press("down", "enter", "down", "down", "enter")
            await app.workers.wait_for_complete()
            self.assertEqual(desk.current, "22")
            self.start.assert_called_with(desk.exe, ("model", "claude:opus"), self.a)
            await pilot.press("alt+m", "end", "enter")
            self.assertEqual(desk.current, "11")
            desk.views["11"].state = "running"
            await pilot.press("alt+m", "enter")
            self.assertEqual(bytes(desk.views["11"]._typed), b"/model")
            self.assertEqual(self.start.call_count, 2)

    async def test_escape_and_custom_model(self):
        app = Picker()
        async with app.run_test(size=(60, 18)) as pilot:
            await pilot.press("alt+m", "enter", "escape", "escape")
            self.start.assert_not_called()
            await pilot.press("f8", "alt+m", "down", "down", "enter", "tab")
            self.assertIsInstance(app.screen, AgentMenu)
            app.screen.query_one(Input).value = "example/model"
            await pilot.press("enter")
            await app.workers.wait_for_complete()
            self.assertEqual(self.start.call_args.args[1], ("model", "opencode:example/model"))

    async def test_local_discovery_is_explicit(self):
        app = Picker()
        with patch("cdesk.agent_menu.installed_models", return_value={"ollama:local": "Local"}) as scan:
            async with app.run_test() as pilot:
                await pilot.press("alt+m", "end", "enter")
                scan.assert_not_called()
                await pilot.press("f5")
                await app.workers.wait_for_complete()
                await pilot.press("enter")
                await app.workers.wait_for_complete()
                self.assertEqual(self.start.call_args.args[1], ("model", "ollama:local"))

    def test_cache_only_offers_visible_valid_ids(self):
        with TemporaryDirectory() as folder, patch.dict("os.environ", CODEX_HOME=folder):
            path = Path(folder) / "models_cache.json"
            path.write_text('{"models":[{"slug":"good","visibility":"list"},'
                            '{"slug":"--bad","visibility":"list"},{"slug":"hidden"}]}')
            self.assertEqual(cached_codex(), ["good"])
            path.write_text("broken")
            self.assertEqual(cached_codex(), [])

    @patch("scripts.check_claude.run")
    def test_reconnect_probe_advances_past_first_frame(self, read):
        from scripts.check_claude import observe
        read.side_effect = [b"0 65536 running\n" + b"."*65532 + b"Dark",
                            b"65536 65541 running\n mode"]
        observe("123", b"Dark mode")
        self.assertEqual(read.call_args.args, ("read", "123", "65536"))
