from pathlib import Path
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from cdesk.__main__ import Picker
from cdesk.sessions import Session


class PickerTest(IsolatedAsyncioTestCase):
    async def test_idle_refresh_pauses_while_browsing_or_filtering(self):
        first = Session("1", Path("alpha"), "one")
        new = Session("2", Path.cwd(), "beta two")
        with patch("cdesk.__main__.recent", side_effect=[[first], [new, first]]) as scan:
            app = Picker()
            async with app.run_test() as pilot:
                app.refresh_idle()
                await app.workers.wait_for_complete()
                self.assertEqual(app.rows, [new, first])
                await pilot.press("b")
                app.refresh_idle()
                await pilot.press("backspace", "down")
                app.refresh_idle()
                self.assertEqual(scan.call_count, 2)
                await pilot.press("enter")
            self.assertEqual(app.return_value, new)

    async def test_unreadable_launcher(self):
        with patch("cdesk.__main__.active_profile", side_effect=PermissionError("denied")):
            app = Picker()
            async with app.run_test() as pilot:
                await pilot.press("a", "enter")
                self.assertEqual(app.rows, [])
                await pilot.press("escape")

    async def test_search(self):
        items = [Session("1", Path("alpha"), "one"), Session("2", Path.cwd(), "beta [two]")]
        with patch("cdesk.__main__.recent", return_value=items):
            app = Picker()
            async with app.run_test() as pilot:
                await pilot.press("b", "e", "enter")
            self.assertEqual(app.return_value, items[1])

    async def test_missing_workspace_keeps_picker_open(self):
        from tempfile import TemporaryDirectory
        from textual.widgets import Input

        with TemporaryDirectory() as tmp:
            missing = Session("1", Path(tmp) / "removed", "match one")
            valid = Session("2", Path(tmp), "match two")
            with patch("cdesk.__main__.recent", return_value=[missing, valid]):
                app = Picker()
                async with app.run_test() as pilot:
                    await pilot.press("m", "enter")
                    self.assertIn("Workspace unavailable", str(app.query_one("#scope").content))
                    self.assertEqual(app.query_one(Input).value, "m")
                    await pilot.press("down", "down", "enter")
                self.assertEqual(app.return_value, valid)

    async def test_empty(self):
        with patch("cdesk.__main__.recent", return_value=[]):
            async with Picker().run_test() as pilot:
                await pilot.press("enter", "f5", "escape")

    async def test_idle_scan_cannot_overwrite_manual_refresh(self):
        from threading import Event
        started, release = Event(), Event()
        newest = Session("2", Path("new"), "manual")

        def scan(root, cache):
            if not started.is_set():
                started.set()
                release.wait(3)
                cache["stale"] = True
                return []
            return [newest]

        with patch("cdesk.__main__.recent", return_value=[]):
            app = Picker()
            async with app.run_test() as pilot:
                self.enterContext(patch("cdesk.__main__.recent", side_effect=scan))
                app.refresh_idle()
                app.refresh_idle()
                await pilot.pause()
                self.assertTrue(started.is_set())
                app.action_reload()
                release.set()
                await app.workers.wait_for_complete()
                self.assertEqual(app.rows, [newest])
                self.assertNotIn("stale", app.index)

    async def test_project_home_and_history(self):
        items = [Session(str(i), Path(f"project{i//2}"), f"Title {i}", "Sonnet")
                 for i in range(18)]
        with patch("cdesk.__main__.recent", return_value=items):
            app = Picker()
            async with app.run_test(size=(120, 30)) as pilot:
                self.assertEqual(app.rows, items[:12:2])
                await pilot.press("alt+d")
                self.assertEqual(app.rows, items[:2])
                await pilot.press("ctrl+r", "ctrl+r")
                self.assertEqual(app.rows, items)
                await pilot.resize_terminal(56, 16)
                await pilot.press("f11")
                self.assertIsNone(app.terminal_action)
                self.assertTrue(app.query_one("#home").has_class("small"))
                await pilot.press("ctrl+f", "s", "o", "n")
                self.assertEqual(app.rows, items)

    async def test_new_without_claude_keeps_picker_open(self):
        from cdesk.models import Models
        from cdesk.sessions import Profile

        with (patch("cdesk.__main__.active_profile", return_value=Profile(Path("fresh"), None)),
              patch("cdesk.__main__.recent", return_value=[])):
            app = Picker()
            async with app.run_test() as pilot:
                await pilot.press("ctrl+n")
                self.assertIsInstance(app.screen, Models)
                await pilot.press("escape")
                self.assertFalse(app.new_chat)
                self.assertTrue(app.query_one("#welcome").display)
