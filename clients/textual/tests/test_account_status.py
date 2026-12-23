import os
from pathlib import Path
import subprocess
from threading import Event
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.widgets import Static

from cdesk.__main__ import Accounts, Picker
from cdesk.account_status import sign_in_status
from cdesk.sessions import Profile


HOME = Profile(Path("home"), "claude.cmd")
WORK = Profile(Path("work profile"), "claude.exe", True)


class StatusTest(IsolatedAsyncioTestCase):
    async def test_status_stays_on_its_profile_and_history_warning_survives_switch(self):
        from textual.widgets import OptionList
        with (patch("cdesk.__main__.active_profile", return_value=HOME),
              patch("cdesk.__main__.accounts", return_value=[HOME, WORK]),
              patch("cdesk.__main__.shared_histories", return_value={HOME.home, WORK.home}),
              patch("cdesk.__main__.recent", return_value=[]),
              patch("cdesk.__main__.sign_in_status", side_effect=["Signed in", "Signed out"])):
            app = Picker()
            async with app.run_test() as pilot:
                await pilot.press("f3", "enter", "ctrl+s")
                await app.workers.wait_for_complete()
                await pilot.press("down", "ctrl+s")
                await app.workers.wait_for_complete()
                options = app.screen.query_one(OptionList)
                self.assertIn("Signed in", str(options.get_option_at_index(0).prompt))
                self.assertIn("Signed out", str(options.get_option_at_index(1).prompt))
                await pilot.press("enter")
                self.assertEqual(app.profile, WORK)
                self.assertIn("Shared history", str(app.query_one("#scope", Static).content))

    def test_native_only_and_scoped(self):
        with (patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": "other"}, clear=True),
              patch("cdesk.account_status.shutil.which", return_value="claude.exe"),
              patch("cdesk.account_status.subprocess.run") as run):
            run.return_value.stdout = b'{"loggedIn":true,"email":"private@example.com"}'
            run.return_value.returncode = 0
            self.assertEqual(sign_in_status(HOME), "Signed in")
            self.assertEqual(run.call_args.args[0], ["claude.exe", "auth", "status", "--json"])
            options = run.call_args.kwargs
            self.assertFalse(options["shell"])
            self.assertEqual(options["env"]["CLAUDE_CONFIG_DIR"], str(HOME.home.absolute()))
            self.assertEqual(os.environ["CLAUDE_CONFIG_DIR"], "other")
            run.return_value.stdout = b'{"loggedIn":false}'
            run.return_value.returncode = 1
            self.assertEqual(sign_in_status(WORK), "Signed out")

    def test_unknown_for_override_or_missing_native_cli(self):
        with (patch.dict(os.environ, {"ANTHROPIC_API_KEY": "fixture"}, clear=True),
              patch("cdesk.account_status.shutil.which", return_value=None),
              patch("cdesk.account_status.subprocess.run") as run):
            self.assertIn("override", sign_in_status(WORK))
            del os.environ["ANTHROPIC_API_KEY"]
            self.assertIn("Missing", sign_in_status(WORK))
            run.assert_not_called()

    def test_unknown_for_timeout_and_invalid_status(self):
        with (patch.dict(os.environ, {}, clear=True),
              patch("cdesk.account_status.shutil.which", return_value="claude.exe"),
              patch("cdesk.account_status.subprocess.run") as run):
            run.return_value.returncode = 0
            for value in (b'{"loggedIn":"false"}', b'private', b'[]'):
                run.return_value.stdout = value
                self.assertEqual(sign_in_status(HOME), "Unknown · Could not verify sign-in")
            run.side_effect = subprocess.TimeoutExpired("private", 10)
            self.assertEqual(sign_in_status(HOME), "Unknown · Check timed out")
            run.side_effect = OSError("private")
            self.assertEqual(sign_in_status(HOME), "Unknown · Could not verify sign-in")

    async def test_only_check_on_request_and_ignore_stale_result(self):
        release = Event()

        def check(profile):
            if profile == WORK:
                release.wait(4)
                return "Signed out"
            return "Signed in"

        with (patch("cdesk.__main__.active_profile", return_value=HOME),
              patch("cdesk.__main__.accounts", return_value=[HOME, WORK]),
              patch("cdesk.__main__.recent", return_value=[]),
              patch("cdesk.__main__.sign_in_status", side_effect=check) as probe):
            app = Picker()
            async with app.run_test() as pilot:
                await pilot.press("f3", "enter", "down")
                probe.assert_not_called()
                status = app.screen.query_one("#sign-in", Static)
                try:
                    await pilot.press("ctrl+s", "up")
                    probe.assert_called_once_with(WORK)
                finally:
                    release.set()
                await app.workers.wait_for_complete()
                self.assertEqual(str(status.render()), Accounts.HINT)
                await pilot.press("ctrl+s")
                await app.workers.wait_for_complete()
                self.assertIn("Signed in", str(status.render()))
                self.assertEqual(app.profile, HOME)
                await pilot.press("escape")
