import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch
from uuid import uuid4

from textual.widgets import Input

from cdesk.__main__ import Picker
from cdesk.sessions import Profile, Session, accounts, launch, shared_histories


class SharedHistoryTests(IsolatedAsyncioTestCase):
    def test_physical_identity_and_unavailable_root(self):
        from types import SimpleNamespace
        profiles = [Profile(Path(name), None) for name in ("one", "two", "three", "four")]
        first = SimpleNamespace(st_dev=1, st_ino=2)
        other_disk = SimpleNamespace(st_dev=2, st_ino=2)
        with patch.object(Path, "stat", side_effect=[first, first, other_disk, PermissionError()]):
            self.assertEqual(shared_histories(profiles), {Path("one"), Path("two")})



class AccountsTest(IsolatedAsyncioTestCase):
    def test_child_profile_does_not_change_parent(self):
        with TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            personal = home / ".claude"
            work = home / ".claude-work"
            (work / "projects").mkdir(parents=True)
            (home / ".claude-unrelated").mkdir()
            with (patch("cdesk.sessions.Path.home", return_value=home),
                    patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(personal)}, clear=True),
                    patch("cdesk.sessions.shutil.which", return_value="claude.exe"),
                    patch("cdesk.sessions.subprocess.run") as run):
                default, other = accounts()
                self.assertEqual(other.home, work)
                launch(other)
                self.assertEqual(run.call_args.args[0], ["claude.exe"])
                self.assertEqual(run.call_args.kwargs["env"]["CLAUDE_CONFIG_DIR"], str(work))
                item = Session(str(uuid4()), home, "hello")
                launch(other, item)
                self.assertEqual(run.call_args.args[0][1:], ["--resume", item.id])
                self.assertEqual(run.call_args.kwargs["cwd"], home)
                self.assertEqual(os.environ["CLAUDE_CONFIG_DIR"], str(personal))
                self.assertEqual(default.home, personal)
                for key in ("ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL",
                            "CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR",
                            "CLAUDE_CODE_API_KEY_FILE_DESCRIPTOR"):
                    with self.subTest(key=key), patch.dict(os.environ, {key: "fixture"}):
                        with self.assertRaisesRegex(ValueError, "authentication override"):
                            launch(other)
                self.assertEqual(run.call_count, 2)

    async def test_switch_refresh_cancel_and_return(self):
        a = Profile(Path("personal"), "claude.cmd")
        b = Profile(Path("work"), "claude.exe", True)
        def scan(root, cache):
            return [Session("1", root, root.parent.name)]
        with (patch("cdesk.__main__.active_profile", return_value=a),
                patch("cdesk.__main__.accounts", return_value=[a, b]),
                patch("cdesk.__main__.recent", side_effect=scan)):
            app = Picker()
            async with app.run_test() as pilot:
                await pilot.press("p", "f3", "enter", "down", "enter", "f5")
                self.assertEqual(app.profile, b)
                self.assertEqual(app.query_one(Input).value, "")
                self.assertEqual([s.title for s in app.rows], ["work"])
                await pilot.press("f3", "enter", "up", "escape")
                self.assertEqual(app.profile, b)
                await pilot.press("f3", "enter", "up", "enter")
                self.assertEqual(app.profile, a)
                self.assertEqual([s.title for s in app.rows], ["personal"])
                await pilot.press("ctrl+n")
            self.assertTrue(app.new_chat)
