import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from cdesk.measure import resources, snapshot


class MeasureTests(TestCase):
    @skipUnless(os.name == "nt", "Windows process counters")
    def test_real_working_set_and_cpu_without_spawning(self):
        with patch("subprocess.Popen", side_effect=AssertionError):
            first = resources(os.getpid())
            second = resources(os.getpid())
        self.assertEqual(set(first), {"cpu_ms", "rss_bytes"})
        self.assertGreater(first["rss_bytes"], 0)
        self.assertGreaterEqual(second["cpu_ms"], first["cpu_ms"])

    def test_invalid_pids(self):
        for pid in (0, -1, True, 2**32, "123"):
            self.assertEqual(resources(pid), {})

    def test_missing_git(self):
        with patch("cdesk.measure.shutil.which", return_value=None):
            self.assertEqual(snapshot(Path.cwd()), {})

    def test_snapshot_excludes_content_and_never_refreshes_index(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}

            def git(*args):
                return subprocess.check_output(
                    ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                     "-c", "commit.gpgSign=false", "-c", "core.hooksPath=nohooks", *args],
                    cwd=root, env=env)

            git("init", "-q")
            self.assertEqual(snapshot(root), {})
            tracked = root / "private-name"
            tracked.write_bytes(b"before")
            git("add", "private-name")
            git("commit", "-qm", "fixture")
            head = git("rev-parse", "HEAD").decode().strip()
            self.assertEqual(snapshot(root), {"head": head, "dirty": False, "changed": 0})
            before = (root / ".git/index").read_bytes()
            tracked.write_bytes(b"private data")
            folder = root / "untracked"
            folder.mkdir()
            for name in ("a", "b"):
                (folder / name).touch()
            with patch.dict(os.environ, {"GIT_DIR": "unrelated"}):
                self.assertEqual(snapshot(folder), {"head": head, "dirty": True, "changed": 3})
            with patch("cdesk.measure._STATUS_LIMIT", 8):
                self.assertEqual(snapshot(root), {})
            self.assertEqual((root / ".git/index").read_bytes(), before)
