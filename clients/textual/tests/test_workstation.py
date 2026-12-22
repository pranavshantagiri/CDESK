from pathlib import Path
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.widgets import Input

from cdesk.__main__ import Picker
from cdesk.persistent import start_host
from cdesk.sessions import Profile
from cdesk.workstation import Workstation


class WorkstationTest(IsolatedAsyncioTestCase):
    def setUp(self):
        self.profile = Profile(Path("fixture"), None)
        self.enterContext(patch("cdesk.__main__.active_profile", return_value=self.profile))
        self.enterContext(patch("cdesk.__main__.recent", return_value=[]))
        self.enterContext(patch("cdesk.__main__.daemon_path", return_value=Path(__file__)))
        self.enterContext(patch("cdesk.controls.shortcuts", return_value={}))
        self.enterContext(patch("cdesk.terminal_view.TerminalView.follow"))
        self.hosts = self.enterContext(patch("cdesk.workstation.hosts", return_value=[
            ("12", "running", "cmd.exe", "home", "alpha"),
            ("24", "running", "claude.exe", "office", "beta"),
        ]))

    async def test_confirm_split_stop(self):
        app = Picker()
        with patch("cdesk.terminals.daemon") as call:
            async with app.run_test(size=(64, 20)) as pilot:
                await pilot.press("f8")
                await app.workers.wait_for_complete()
                desk = app.screen
                self.assertLessEqual(desk.query_one("#empty").region.right, 64)
                await pilot.press("enter", "f6", "down", "enter", "ctrl+delete", "escape")
                call.assert_not_called()
                self.assertEqual(desk.pair, ["12", "24"])
                self.hosts.return_value = self.hosts.return_value[:1]
                await pilot.press("ctrl+delete", "y")
                await app.workers.wait_for_complete()
                call.assert_called_once_with(desk.exe, "stop", "24")
                self.assertEqual(desk.current, "12")
                self.assertEqual(list(desk.views), ["12"])
                self.assertEqual(list(desk.records), ["12"])

    async def test_open_split_change_focus_detach_and_return(self):
        app = Picker()
        async with app.run_test(size=(120, 32)) as pilot:
            await pilot.press("x", "f8")
            await app.workers.wait_for_complete()
            desk = app.screen
            self.assertIsInstance(desk, Workstation)
            self.assertFalse(desk.views)
            await pilot.press("enter")
            self.assertEqual(desk.current, "12")
            await pilot.press("f6", "down", "enter")
            self.assertEqual(desk.pair, ["12", "24"])
            self.assertTrue(all(view.display for view in desk.views.values()))
            await pilot.press("f7", "y")
            self.assertEqual(desk.views["12"]._typed, b"y")
            self.assertFalse(desk.views["24"]._typed)
            await pilot.press("f6", "f5")
            self.assertEqual(desk.current, "24")
            self.assertFalse(desk.views["12"].display)
            await pilot.press("f9")
            self.assertEqual(list(desk.views), ["12"])
            await pilot.press("f8")
            self.assertEqual(app.query_one(Input).value, "x")

    async def test_open_initial_host(self):
        app = Picker()
        async with app.run_test(size=(120, 32)) as pilot:
            app.push_screen(Workstation(Path(__file__), self.profile, "24"))
            await pilot.pause()
            await app.workers.wait_for_complete()
            self.assertEqual(app.screen.current, "24")
            self.assertEqual(list(app.screen.views), ["24"])

    async def test_compact_status_survives_switch_and_refresh(self):
        app = Picker()
        async with app.run_test() as pilot:
            await pilot.press("f8")
            await app.workers.wait_for_complete()
            desk = app.screen
            await pilot.press("enter", "f12")
            line = desk.query_one("#line")
            self.assertIn("#12", str(line.content))
            self.assertNotIn("alpha", str(line.content))
            await pilot.press("f4", "down", "enter")
            await app.workers.wait_for_complete()
            self.assertIn("#24", str(line.content))
            self.assertNotIn("office", str(line.content))
            await pilot.press("f12")
            self.assertIn("office", str(line.content))

    async def test_explicit_starts_and_hide_sidebar(self):
        app = Picker()
        self.hosts.return_value = []
        with patch("cdesk.workstation.start_host", side_effect=["15", "28"]) as launch:
            async with app.run_test() as pilot:
                await pilot.press("f8", "f2")
                await app.workers.wait_for_complete()
                self.assertEqual(app.screen.current, "15")
                await pilot.press("alt+h")
                self.assertFalse(app.screen.query_one("#tabs").display)
                await pilot.press("alt+h")
                self.assertTrue(app.screen.query_one("#tabs").display)
                await pilot.press("f3")
                await app.workers.wait_for_complete()
                self.assertEqual(app.screen.current, "28")
                await pilot.press("f10")
                self.assertFalse(app.screen.query_one("#rail").display)
                self.assertEqual([call.args[1] for call in launch.call_args_list],
                                 [("shell", None), ("new", None)])

    def test_shell_ignores_untrusted_current_directory(self):
        with (patch.dict("os.environ", {"SystemRoot": "Windows"}),
              patch("cdesk.persistent.subprocess.run") as run):
            run.return_value.returncode = 0
            run.return_value.stdout = "991"
            self.assertEqual(start_host("host", ("shell", None), self.profile), "991")
            self.assertEqual(run.call_args.args[0][2:], [Path("Windows/System32/cmd.exe"), "/d"])

    async def test_quiet_sidebar_backs_off_and_hidden_sidebar_stops(self):
        app = Picker()
        async with app.run_test() as pilot:
            await pilot.press("f8")
            await app.workers.wait_for_complete()
            desk = app.screen
            self.hosts.reset_mock()
            for _ in range(15):
                desk.refresh_hosts()
                await app.workers.wait_for_complete()
            self.assertEqual(self.hosts.call_count, 5)
            desk.query_one("#rail").display = False
            for _ in range(15):
                desk.refresh_hosts()
            await app.workers.wait_for_complete()
            self.assertEqual(self.hosts.call_count, 5)
            desk.action_browse()
            await app.workers.wait_for_complete()
            self.assertEqual(self.hosts.call_count, 6)
