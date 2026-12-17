from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from cdesk.__main__ import Picker
from cdesk.models import Models, model_command, parse
from cdesk.sessions import Profile


class ModelTests(IsolatedAsyncioTestCase):
    def test_reject_invalid_ids(self):
        for value in ("cmd:shell", "opencode:name", "codex:--help", "ollama:", "ollama:x & dir"):
            with self.assertRaises(ValueError):
                parse(value)

    @patch("cdesk.models.shutil.which", return_value="client.exe")
    def test_arguments(self, _):
        self.assertEqual(model_command("opencode:provider/model", None),
                         (["client.exe", "--model", "provider/model"], {}))
        args, options = model_command("ollama:qwen3:0.6b", None)
        self.assertEqual(args[1:], ["run", "qwen3:0.6b", "--keepalive", "1m"])
        self.assertEqual(options["env"]["OLLAMA_HOST"], "http://127.0.0.1:11434")

    async def test_model_picker(self):
        with TemporaryDirectory() as tmp, patch("cdesk.__main__.active_profile",
                return_value=Profile(Path(tmp), None)), patch("cdesk.models.model_command") as build:
            app = Picker()
            async with app.run_test() as pilot:
                await pilot.press("f1")
                self.assertIsInstance(app.screen, Models)
                build.assert_not_called()
                await pilot.press("down", "enter")
            self.assertEqual(app.terminal_action, ("model", "codex"))
