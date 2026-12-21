import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.app import App
from textual.widgets import OptionList, Static

from cdesk.flights import Flights, recorder, summary


class Fixture(App):
    profile = None

    def on_mount(self):
        self.push_screen(Flights(), self.exit)


class FlightsTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(recorder, "_path", return_value=self.folder / "events.db"))

    async def test_jump_between_failures(self):
        sid = recorder.create("shell")
        recorder.emit(sid, "error", stage="git")
        recorder.emit(sid, "tool", tool="test", status="failed")
        recorder.emit(sid, "exit", code=7, duration_ms=12)
        app = Fixture()
        async with app.run_test() as pilot:
            await app.workers.wait_for_complete()
            await pilot.press("enter")
            await app.workers.wait_for_complete()
            for index in (2, 3, 2):
                await pilot.press("f6")
                self.assertEqual(app.screen.query_one(OptionList).highlighted, index)

    async def test_empty_and_record_shell(self):
        app = Fixture()
        async with app.run_test() as pilot:
            await app.workers.wait_for_complete()
            self.assertFalse(list(self.folder.iterdir()))
            await pilot.press("f2")
        self.assertEqual(app.return_value, "shell")

    @patch("cdesk.models.model_command")
    async def test_record_model(self, _):
        app = Fixture()
        async with app.run_test() as pilot:
            await app.workers.wait_for_complete()
            await pilot.press("n", "down", "enter")
        self.assertEqual(app.return_value, "codex")

    async def test_browse_export_and_confirm_deletion(self):
        sid = recorder.create("shell")
        recorder.emit(sid, "git", head="a"*40, dirty=False, changed=0)
        recorder.emit(sid, "resource", cpu_ms=2, rss_bytes=1048576)
        recorder.emit(sid, "usage", input_tokens=2, cost_usd=0.1)
        recorder.emit(sid, "usage", input_tokens=6, context_used=5, context_limit=20)
        recorder.emit(sid, "exit", code=0, duration_ms=30)
        app = Fixture()
        async with app.run_test() as pilot:
            await app.workers.wait_for_complete()
            await pilot.press("enter")
            await app.workers.wait_for_complete()
            self.assertEqual(app.screen.query_one(OptionList).option_count, 6)
            text = str(app.screen.query_one("#flight-summary", Static).content)
            for part in ("in 6", "USD 0.1", "5 / 20", "1.00 MiB"):
                self.assertIn(part, text)
            await pilot.press("e")
            await app.workers.wait_for_complete()
            path, = list((self.folder / "reports").glob("*.json"))
            self.assertEqual(json.loads(path.read_text())["sid"], sid)
            await pilot.press("delete", "escape")
            self.assertEqual(recorder.sessions(), [sid])
            await pilot.press("delete", "y")
            await app.workers.wait_for_complete()
            self.assertEqual(recorder.sessions(), [])
            self.assertTrue(path.exists())

    def test_unreported_usage_is_unknown(self):
        self.assertIn("Cost unknown", summary([]))
        self.assertIn("Context ? / ?", summary([]))

    async def test_picker_routes_ctrl_t_without_opening_a_database(self):
        from cdesk.__main__ import Picker
        from cdesk.sessions import Profile

        with (patch("cdesk.__main__.active_profile", return_value=Profile(self.folder, None)),
              patch("cdesk.__main__.shortcuts", return_value={})):
            app = Picker()
            async with app.run_test() as pilot:
                await pilot.press("x", "ctrl+t")
                await app.workers.wait_for_complete()
                self.assertIsInstance(app.screen, Flights)
                self.assertFalse(list(self.folder.iterdir()))
                await pilot.press("f2")
            self.assertEqual(app.terminal_action, ("record", "shell"))
