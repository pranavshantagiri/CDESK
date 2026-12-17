import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.widgets import Input

from cdesk.__main__ import Picker
from cdesk.review import Review, snapshot
from cdesk.sessions import Session


class ReviewTests(IsolatedAsyncioTestCase):
    def test_index_and_worktree_are_unchanged(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "nested"
            folder.mkdir()
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            subprocess.run(["git", "init", "-q"], cwd=root, env=env, check=True)
            path = root / "sample.txt"
            path.write_text("first\n")
            subprocess.run(["git", "add", "sample.txt"], cwd=root, env=env, check=True)
            path.write_text("second\n")
            (folder / "new.txt").write_text("private text")
            index = root / ".git" / "index"
            before = index.read_bytes()
            staged = snapshot(folder, True)[1]
            unstaged = snapshot(folder, False)[1]
            self.assertIn("+first", staged)
            self.assertNotIn("+second", staged)
            self.assertIn("+second", unstaged)
            self.assertIn("nested/new.txt", unstaged)
            self.assertNotIn("private text", unstaged)
            self.assertEqual(index.read_bytes(), before)
            self.assertEqual(path.read_text(), "second\n")

    async def test_review_and_return(self):
        chat = Session("abc", Path("demo"), "title")
        with (patch("cdesk.__main__.recent", return_value=[chat]),
              patch("cdesk.__main__.shortcuts", return_value={}),
              patch("cdesk.review.snapshot", return_value=("demo", "@@ -1 +1 @@\n-old\n+[red]")) as load):
            app = Picker()
            async with app.run_test(size=(120, 26)) as pilot:
                await pilot.press("t", "ctrl+g")
                await app.workers.wait_for_complete()
                self.assertIsInstance(app.screen, Review)
                load.assert_called_with(chat.cwd, False)
                self.assertTrue(app.screen.split)
                await pilot.press("s", "tab")
                await app.workers.wait_for_complete()
                self.assertFalse(app.screen.split)
                load.assert_called_with(chat.cwd, True)
                await pilot.press("escape")
                self.assertEqual(app.query_one(Input).value, "t")

    def test_large_binary_unicode_and_renamed_files(self):
        from cdesk.review import PREVIEW_BYTES, render_patch
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}

            def git(*args):
                return subprocess.check_output(["git", "-c", "core.quotePath=false", *args],
                                               cwd=root, env=env)

            git("init", "-q")
            (root / "old.txt").write_bytes(b"original\n")
            (root / "blob").write_bytes(b"\0data")
            git("add", ".")
            git("-c", "user.email=test@example.invalid", "-c", "user.name=Test",
                "-c", "commit.gpgSign=false", "commit", "-qm", "fixture")
            git("mv", "old.txt", "caf\u00e9.txt")
            (root / "blob").write_bytes(b"\0other")
            before = (root / ".git/index").read_bytes()
            for staged in (True, False):
                patch_text = snapshot(root, staged)[1]
                expected = git("diff", *(["--cached"] if staged else [])).decode("utf8")
                self.assertEqual(patch_text, expected)
                for split in (True, False):
                    self.assertTrue(render_patch(patch_text, split).rows)
            self.assertEqual((root / ".git/index").read_bytes(), before)
            huge = root / "caf\u00e9.txt"
            huge.write_bytes(b"x" * (PREVIEW_BYTES * 4))
            limited = snapshot(root, False)[1]
            self.assertIn("Preview capped", limited)
            self.assertLess(len(limited), PREVIEW_BYTES + 100)
            self.assertEqual(huge.stat().st_size, PREVIEW_BYTES * 4)
            self.assertEqual((root / ".git/index").read_bytes(), before)
