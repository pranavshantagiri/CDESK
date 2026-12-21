from pathlib import Path
import subprocess
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.app import App
from textual.widgets import OptionList, Static

from cdesk.sessions import Profile, Session
from cdesk.terminals import Terminals


EXE = Path("fixture/cdeskd.exe")
CHAT = Session("abc", Path("demo"), "Demo [test]")


class Fixture(App):
    def __init__(self, session=CHAT):
        super().__init__()
        self.menu = Terminals(EXE, Profile(Path("work"), None), session)
        self.results = []

    def on_mount(self):
        self.push_screen(self.menu, self.results.append)


class TerminalTest(IsolatedAsyncioTestCase):
    async def test_confirm_stop_host(self):
        app = Fixture()
        with patch("cdesk.terminals.daemon") as call:
            call.side_effect = ["9 running", "", ""]
            async with app.run_test() as pilot:
                await app.workers.wait_for_complete()
                await pilot.press("ctrl+delete", "escape")
                self.assertEqual(call.call_count, 1)
                await pilot.press("ctrl+delete", "y")
                await app.workers.wait_for_complete()
                self.assertEqual(call.call_args_list[1].args, (EXE, "stop", "9"))
                self.assertFalse(app.menu.rows)

    async def test_select_only_valid_hosts(self):
        app = Fixture()
        with patch("cdesk.terminals.subprocess.run") as run:
            run.return_value.stdout = "5 running\ninvalid row\n9999999999 running\n7 exit=2\n"
            async with app.run_test() as pilot:
                await app.workers.wait_for_complete()
                self.assertEqual(app.menu.rows, [("5", "running"), ("7", "exit=2")])
                await pilot.press("down", "enter")
                self.assertEqual(app.results, [("attach", "7")])
            run.assert_called_once()
            self.assertEqual(run.call_args.args, ([EXE, "list", "--details"],))

    async def test_show_labels_and_clear_only_finished(self):
        app = Fixture()
        with patch("cdesk.terminals.daemon") as call:
            active = "5 running\tclaude.exe\twork\tproject [demo]\n"
            call.side_effect = [active + "7 exit=0\tcmd.exe\ttest\tsample folder\n", "", active]
            async with app.run_test() as pilot:
                await app.workers.wait_for_complete()
                options = app.menu.query_one(OptionList)
                label = options.get_option_at_index(0).prompt.plain
                for part in ("#5", "claude.exe", "work", "project [demo]"):
                    self.assertIn(part, label)
                await pilot.press("delete")
                self.assertEqual(call.call_count, 1)
                await pilot.press("down", "delete")
                await app.workers.wait_for_complete()
                self.assertEqual([c.args for c in call.call_args_list], [
                    (EXE, "list", "--details"), (EXE, "clear", "7"), (EXE, "list", "--details"),
                ])
                self.assertEqual(options.option_count, 1)
                self.assertEqual(app.results, [])

    async def test_stale_finished_entry_does_not_fall_back_to_stop(self):
        app = Fixture()
        with patch("cdesk.terminals.daemon") as call:
            call.side_effect = ["42 exit=1\n", subprocess.CalledProcessError(1, "clear")]
            async with app.run_test() as pilot:
                await app.workers.wait_for_complete()
                await pilot.press("delete")
                await app.workers.wait_for_complete()
                self.assertEqual(call.call_count, 2)
                call.assert_called_with(EXE, "clear", "42")
                self.assertIn("Could not confirm", str(app.menu.query_one("#host-status").render()))

    async def test_no_implicit_start(self):
        app = Fixture(None)
        with patch("cdesk.terminals.hosts", return_value=[]):
            async with app.run_test() as pilot:
                await pilot.press("enter", "ctrl+r")
                self.assertEqual(app.results, [])
                await pilot.press("ctrl+n")
                self.assertEqual(app.results, [("new", None)])

    async def test_explicit_resume(self):
        app = Fixture()
        with patch("cdesk.terminals.hosts", return_value=[("5", "running")]):
            async with app.run_test() as pilot:
                await pilot.press("ctrl+r")
                self.assertEqual(app.results, [("resume", CHAT)])

    async def test_timeout_refresh_and_cancel(self):
        app = Fixture()
        with patch("cdesk.terminals.hosts", side_effect=[
            subprocess.TimeoutExpired("list", 5), [("42", "running")],
        ]):
            async with app.run_test() as pilot:
                await app.workers.wait_for_complete()
                status = app.menu.query_one("#host-status", Static)
                self.assertIn("timed out", str(status.render()))
                await pilot.press("f5")
                await app.workers.wait_for_complete()
                self.assertEqual(app.menu.rows, [("42", "running")])
                await pilot.press("escape")
                self.assertEqual(app.results, [None])
