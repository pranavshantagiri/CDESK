import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from cdesk.sessions import recent, resume


class SessionsTest(TestCase):
    def test_read_only_and_resume(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "project with spaces"
            folder.mkdir()
            key = str(uuid4())
            path = folder / f"{key}.jsonl"
            row = dict(sessionId=key, cwd=str(folder), type="user",
                       message={"content": [{"type": "text", "text": "fix\n[bug]"}]})
            path.write_text("broken\n" + json.dumps(row) + "\n{")
            before = path.read_bytes()
            (folder / "invalid.jsonl").write_bytes(before)
            (folder / f"{uuid4()}.jsonl").write_bytes(before)
            session, = recent(Path(tmp))
            self.assertEqual(session.title, "fix [bug]")
            self.assertEqual(before, path.read_bytes())
            with patch("cdesk.sessions.shutil.which", return_value="claude.cmd"), patch(
                    "cdesk.sessions.subprocess.run") as run:
                resume(session)
                run.assert_called_once_with(["claude.cmd", "--resume", key], cwd=folder)
