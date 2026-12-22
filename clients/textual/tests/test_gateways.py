import json
import os
from pathlib import Path
from subprocess import CompletedProcess
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.widgets import Input, OptionList, Static

from cdesk import gateways
from cdesk.__main__ import Picker
from cdesk.models import model_command
from cdesk.provider_menu import ProviderForm, ProviderMenu, presets
from cdesk.sessions import Profile


class GatewayTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.path = Path(self.enterContext(TemporaryDirectory())) / "providers.json"
        self.enterContext(patch("cdesk.gateways.config_path", return_value=self.path))
        self.enterContext(patch.dict(os.environ))
        os.environ.pop("OPENCODE_CONFIG_CONTENT", None)
        profile = Profile(Path(".claude"), "claude.exe")
        for name, result in {
            "__main__.active_profile": profile, "__main__.recent": [],
            "__main__.daemon_path": Path(__file__), "workstation.hosts": [],
            "agent_menu.accounts": [profile], "terminal_view.TerminalView.follow": None,
            "models.shutil.which": "opencode.exe",
        }.items():
            self.enterContext(patch("cdesk." + name, return_value=result))
        self.start = self.enterContext(patch("cdesk.workstation.start_host", return_value="12"))
        self.check = self.enterContext(patch("cdesk.provider_menu.check", return_value=CompletedProcess(
            [], 0, b"bad\n--bad/foo\nfoo/a\nfoo/b\nfoo/b\nbar/vendor/c\n")))
        self.route = gateways.definition("demo", "http://localhost:3001/v1", "demo", "DEMO_KEY")

    def test_scoped_config_and_no_secret_storage(self):
        gateways.update("demo", self.route)
        spec = "opencode:cdesk-demo/demo"
        os.environ.pop("DEMO_KEY", None)
        with self.assertRaisesRegex(ValueError, "DEMO_KEY"):
            model_command(spec, None)
        os.environ["DEMO_KEY"] = "dummy-secret"
        argv, opts = model_command(spec, None)
        self.assertEqual(argv[1:], ["--model", "cdesk-demo/demo"])
        config = opts["env"]["OPENCODE_CONFIG_CONTENT"]
        self.assertNotIn("dummy-secret", config + self.path.read_text())
        self.assertNotIn("OPENCODE_CONFIG_CONTENT", os.environ)
        provider = json.loads(config)["provider"]["cdesk-demo"]
        self.assertEqual(provider["options"]["apiKey"], "{env:DEMO_KEY}")
        self.assertEqual(provider["options"]["baseURL"], self.route["url"])
        self.assertEqual(model_command("opencode:foo/demo", None)[1], {})
        with self.assertRaises(ValueError):
            model_command("opencode:cdesk-demo/unknown", None)
        os.environ["OPENCODE_CONFIG_CONTENT"] = "{}"
        with self.assertRaisesRegex(ValueError, "already set"):
            model_command(spec, None)

    def test_neon_url_and_validation(self):
        os.environ["NEON_AI_GATEWAY_BASE_URL"] = "https://example.org/v1/"
        self.assertEqual(presets()["Neon AI Gateway"][1], "https://example.org/v1")
        for url in ("http://example.org", "https://user:key@host", "https://host/?key=value",
                    "https://host/{env:KEY}", "http://localhost.evil", "https://host/#fragment"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                gateways.endpoint(url)
        for field, value in (("key", "sk-not-a-name"), ("model", "--flag"), ("model", "{env:X}")):
            with self.assertRaises(ValueError):
                gateways.update("demo", {**self.route, field: value})
        self.assertFalse(self.path.exists())

    def test_existing_or_invalid_file_is_preserved(self):
        gateways.update("demo", self.route)
        with self.assertRaises(ValueError):
            gateways.update("demo", self.route)
        self.path.write_text('{"broken": null}')
        with self.assertRaises(ValueError):
            gateways.update("demo", self.route)
        self.assertEqual(self.path.read_text(), '{"broken": null}')

    async def test_add_edit_launch_and_remove(self):
        app = Picker()
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("alt+p", "down", "down", "enter")
            self.assertIsInstance(app.screen, ProviderForm)
            self.assertEqual(app.screen.query_one("#alias", Input).value, "freellmapi")
            app.screen.query_one("#model", Input).value = "example"
            await pilot.click("#save")
            await pilot.pause()
            self.assertEqual(gateways.load()["freellmapi"]["model"], "example")
            await pilot.press("e")
            app.screen.query_one("#model", Input).value = "other"
            await pilot.click("#save")
            await pilot.pause()
            os.environ["FREELLMAPI_API_KEY"] = "fake"
            await pilot.press("enter")
            await app.workers.wait_for_complete()
            self.assertEqual(self.start.call_args.args[1], ("model", "opencode:cdesk-freellmapi/other"))
            await pilot.press("alt+p", "d", "escape")
            self.assertIn("freellmapi", gateways.load())
            await pilot.press("d", "y")
            self.assertEqual(gateways.load(), {})
            self.check.assert_not_called()

    async def test_open_catalog_filter_and_launch_from_agents(self):
        app = Picker()
        async with app.run_test(size=(65, 19)) as pilot:
            await pilot.press("alt+m", "end", "up", "enter")
            self.assertIsInstance(app.screen, ProviderMenu)
            self.check.assert_not_called()
            await pilot.press("f5")
            await app.workers.wait_for_complete()
            self.check.assert_called_once_with("opencode", "models", "--pure")
            self.assertEqual(app.screen.groups, {"bar": ["vendor/c"], "foo": ["a", "b"]})
            await pilot.press("down", "enter", "tab", "a")
            self.assertEqual(app.screen.query_one(OptionList).option_count, 1)
            await pilot.press("enter")
            await app.workers.wait_for_complete()
            self.assertEqual(self.start.call_args.args[1], ("model", "opencode:foo/a"))

    async def test_palette_and_blank_local_key(self):
        app = Picker()
        async with app.run_test() as pilot:
            await pilot.press("ctrl+p", *"providers")
            await pilot.pause()
            await pilot.press("enter")
            await pilot.pause()
            self.assertIsInstance(app.screen, ProviderMenu)
            await pilot.press("a")
            self.assertIsInstance(app.screen, ProviderForm)
            app.screen.query_one("#alias", Input).value = "local"
            app.screen.query_one("#endpoint", Input).value = "http://127.0.0.1:9000/v1"
            app.screen.query_one("#model", Input).value = "local/model"
            await pilot.click("#save")
            await pilot.pause()
            self.assertNotIn("apiKey", gateways.environment("cdesk-local/local/model")["OPENCODE_CONFIG_CONTENT"])

    async def test_scan_failure_and_cancel_custom(self):
        self.check.side_effect = FileNotFoundError("Install OpenCode first")
        app = Picker()
        async with app.run_test(size=(48, 16)) as pilot:
            await pilot.press("alt+p", "f5")
            await app.workers.wait_for_complete()
            self.assertIn("Install OpenCode", str(app.screen.query_one("#provider-help", Static).render()))
            await pilot.press("a", "escape", "escape")
            self.assertFalse(self.path.exists())
            self.start.assert_not_called()
