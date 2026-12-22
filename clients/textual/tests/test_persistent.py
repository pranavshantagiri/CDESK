import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import Mock, patch
from uuid import uuid4

from cdesk.__main__ import Picker
from cdesk.persistent import connect
from cdesk.sessions import Profile, Session


class PersistentTest(IsolatedAsyncioTestCase):
    async def test_picker_uses_highlighted_session(self):
        chats = [Session(str(uuid4()), Path.cwd(), name) for name in ("one", "two")]
        with (
            patch("cdesk.__main__.recent", return_value=chats),
            patch("cdesk.__main__.daemon_path", return_value=Path(__file__)),
            patch("cdesk.terminals.hosts", return_value=[]),
        ):
            app = Picker()
            async with app.run_test() as pilot:
                await pilot.press("ctrl+r", "down", "down", "f7", "ctrl+r")
            self.assertEqual(app.terminal_action, ("resume", chats[1]))

    def test_child_profile_and_workspace(self):
        with TemporaryDirectory() as root:
            profile = Profile(Path(root), "claude.cmd")
            chat = Session(str(uuid4()), Path(root), "example")
            original = os.getenv("CLAUDE_CONFIG_DIR")
            with (
                patch("cdesk.sessions.active_profile", return_value=profile),
                patch("cdesk.persistent.shutil.which", return_value="native.exe"),
                patch("cdesk.persistent.subprocess.run", side_effect=[
                    Mock(stdout="42", returncode=0), Mock(returncode=0),
                ]) as run,
            ):
                self.assertEqual(connect("host", ("resume", chat), profile), 0)
                start, attach = run.call_args_list
                self.assertEqual(start.kwargs["timeout"], 90)
                self.assertEqual(start.args[0], ["host", "start", "native.exe", "--resume", chat.id])
                self.assertEqual(start.kwargs["env"]["CLAUDE_CONFIG_DIR"], root)
                self.assertEqual(start.kwargs["cwd"], chat.cwd)
                self.assertEqual(os.getenv("CLAUDE_CONFIG_DIR"), original)
                self.assertEqual(attach.args[0], ["host", "attach", "42"])

    def test_invalid_id_never_launches(self):
        with patch("cdesk.persistent.subprocess.run") as run:
            with self.assertRaises(ValueError):
                connect("host", ("attach", "12 bad"), None)
            run.assert_not_called()
