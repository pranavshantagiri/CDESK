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

    @patch("cdesk.models.http.client.HTTPConnection")
    def test_scan_filters_non_chat_and_remote(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.read.side_effect = [
            b'{"models":[{"name":"a:1"},{"name":"embed"},{"name":"remote:cloud"},{"name":"--bad"}]}',
            b'{"capabilities":["completion"]}', b'{"capabilities":["embedding"]}']
        from cdesk.models import installed_models
        self.assertEqual(installed_models(), {"ollama:a:1": "Installed   a:1"})
        connection.return_value.close.assert_called_once()

    async def test_scan_and_launch(self):
        with TemporaryDirectory() as tmp, patch("cdesk.__main__.active_profile",
                return_value=Profile(Path(tmp), None)), patch("cdesk.models.model_command"), patch(
                "cdesk.models.installed_models", side_effect=[OSError(), {"ollama:a": "Installed a"}]):
            app = Picker()
            async with app.run_test() as pilot:
                await pilot.press("f1", "f5")
                await app.workers.wait_for_complete()
                self.assertIn("codex", app.screen.choices)
                await pilot.press("f5")
                await app.workers.wait_for_complete()
                await pilot.press("enter")
            self.assertEqual(app.terminal_action, ("model", "ollama:a"))

    @patch("cdesk.models.OLLAMA_PORT", 45678)
    @patch("cdesk.models.shutil.which", return_value="ollama.exe")
    @patch("cdesk.models.http.client.HTTPConnection")
    def test_discovery_and_launch_share_loopback(self, connection, _):
        from cdesk.models import installed_models
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"models":[]}'
        self.assertEqual(installed_models(), {})
        connection.assert_called_once_with("127.0.0.1", 45678, timeout=2)
        _, options = model_command("ollama:qwen3:0.6b", None)
        self.assertEqual(options["env"]["OLLAMA_HOST"], "http://127.0.0.1:45678")
