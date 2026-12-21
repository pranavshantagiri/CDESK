import json
from pathlib import Path
from subprocess import CompletedProcess
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.app import App
from textual.widgets import OptionList, Static

from cdesk.providers import Providers, status, history


class Example(App):
    source = None

    def on_mount(self):
        self.push_screen(Providers(self.source), self.exit)


class ProviderTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.enterContext(patch("cdesk.providers.model_command",
                                return_value=([str(Path.home() / "mock.exe")], {})))

    @patch("cdesk.providers.check")
    def test_status_never_displays_raw_output(self, check):
        check.return_value = CompletedProcess([], 0, b"Logged in with ChatGPT secret")
        self.assertEqual(status("codex"), "Codex   /   Signed in with ChatGPT")
        check.return_value = CompletedProcess([], 0, b"secret 2 credentials")
        self.assertIn("2 stored", status("opencode"))
        self.assertNotIn("secret", status("opencode"))

    @patch("cdesk.providers.check")
    async def test_no_status_probe(self, check):
        app = Example()
        async with app.run_test() as pilot:
            await pilot.press("enter")
        self.assertEqual(app.return_value, "claude")
        check.assert_not_called()

    async def test_native_codex(self):
        app = Example()
        app.source = "codex"
        async with app.run_test() as pilot:
            await pilot.pause()
        self.assertEqual(app.return_value[0][1:], ["resume", "--all"])

    @patch("cdesk.providers.check")
    async def test_opencode(self, check):
        folder = str(Path.cwd())
        data = [{"id": sid, "directory": folder, "title": "test"} for sid in ["--x", "ses_ok"]]
        check.return_value = CompletedProcess([], 0, json.dumps(data).encode())
        self.assertEqual(history(), [("ses_ok", folder, "test")])
        app = Example()
        app.source = "opencode"
        async with app.run_test() as pilot:
            await app.workers.wait_for_complete()
            await pilot.pause()
            self.assertEqual(app.screen.query_one(OptionList).option_count, 1)
            await pilot.press("escape")
            self.assertEqual(app.screen.query_one(OptionList).highlighted, 2)
            await pilot.press("enter")
            await app.workers.wait_for_complete()
            await pilot.press("enter")
        argv, opts = app.return_value
        self.assertEqual(argv[1:], ["--session", "ses_ok"])
        self.assertEqual(opts, {"cwd": folder})
