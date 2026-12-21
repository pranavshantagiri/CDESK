import json
from hashlib import sha256
import os
from unittest import skipUnless
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from cdesk.sessions import Session, active_profile, recent, resume


class SessionsTest(TestCase):
    def test_refresh_reuses_unchanged_files_and_evicts_deleted_sessions(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "project"
            folder.mkdir()
            key = str(uuid4())
            path = folder / f"{key}.jsonl"
            row = dict(sessionId=key, cwd=str(folder), type="user",
                       message={"content": "first"})
            path.write_text(json.dumps(row))
            digest = sha256(path.read_bytes()).digest()
            cache = {}
            first = recent(root, cache)
            with patch("cdesk.sessions.read_session", side_effect=AssertionError):
                self.assertEqual(recent(root, cache), first)
            self.assertEqual(sha256(path.read_bytes()).digest(), digest)
            row["message"]["content"] = "updated"
            path.write_text(json.dumps(row))
            self.assertEqual(recent(root, cache)[0].title, "updated")
            path.unlink()
            self.assertEqual(recent(root, cache), [])
            self.assertFalse(cache)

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
            with patch("cdesk.sessions.shutil.which", return_value="claude.exe"), patch(
                    "cdesk.sessions.subprocess.run") as run:
                resume(session)
                run.assert_called_once_with(["claude.exe", "--resume", key], cwd=folder)

    def test_shim_profile_and_switch(self):
        with TemporaryDirectory() as tmp:
            home = Path(tmp)
            shim = home / "claude.cmd"
            shim.write_text('@set "CLAUDE_CONFIG_DIR=%USERPROFILE%/work profile"\n')
            with patch("cdesk.sessions.shutil.which", return_value=str(shim)), \
                    patch("cdesk.sessions.Path.home", return_value=home), \
                    patch.dict(os.environ, CLAUDE_CONFIG_DIR=str(home / "personal")):
                profile = active_profile()
                self.assertEqual(profile.home, home / "work profile")
                shim.write_text("rem no override\n")
                self.assertEqual(active_profile().home, home / "personal")
                with self.assertRaisesRegex(ValueError, "profile changed"):
                    resume(Session(str(uuid4()), home, "demo"), profile)

    @skipUnless(os.name == "nt", "Windows batch handoff")
    def test_windows_handoff(self):
        with TemporaryDirectory(prefix="test launcher ") as tmp:
            folder = Path(tmp)
            shim = folder / "claude.cmd"
            shim.write_text("@echo %* > handoff.txt\n")
            project = folder / "sample project"
            project.mkdir()
            session = Session(str(uuid4()), project, "test")
            with patch("cdesk.sessions.shutil.which", return_value=str(shim)):
                self.assertEqual(resume(session, active_profile()), 0)
            self.assertEqual((project / "handoff.txt").read_text().strip(),
                             f"--resume {session.id}")

    def test_recent_skips_invalid_newer_entries_and_caps_results(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "project"
            folder.mkdir()
            self.assertEqual(recent(root / "missing"), [])
            for n in range(55):
                key = str(uuid4())
                path = folder / f"{key}.jsonl"
                path.write_text(json.dumps(dict(sessionId=key, cwd=str(folder), type="user",
                                                message={"content": str(n)})))
                os.utime(path, (1700000000 + n,) * 2)
            (folder / f"{uuid4()}.jsonl").write_text("invalid")
            cache = {}
            self.assertEqual([s.title for s in recent(root, cache)], [str(i) for i in range(54, 4, -1)])
            self.assertEqual(len(cache), 50)


class CleanTitles(TestCase):
    def test_skip_system_and_resume_lines(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "project"
            folder.mkdir()
            key = str(uuid4())
            records = [dict(sessionId=key, cwd=str(folder), type="user", message={"content": value})
                       for value in ["<system-reminder>internal", "cd x ; claude --resume 123", "Build UI"]]
            records.append(dict(sessionId=key, type="assistant", message={"model": "sonnet"}))
            (folder / f"{key}.jsonl").write_text("\n".join(map(json.dumps, records)))
            item, = recent(Path(tmp))
            self.assertEqual((item.title, item.model), ("Build UI", "sonnet"))
