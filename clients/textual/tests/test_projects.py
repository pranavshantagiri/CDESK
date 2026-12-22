import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.widgets import Input
from cdesk.__main__ import Picker
from cdesk.projects import Projects, clone, folders, remember, valid_repo
from cdesk.sessions import Profile


class ProjectTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.addCleanup(os.chdir, Path.cwd())
        self.enterContext(patch("cdesk.projects.saved", return_value=self.root / "folders.json"))
        self.enterContext(patch("cdesk.__main__.active_profile", return_value=Profile(self.root, None)))
        self.enterContext(patch("cdesk.__main__.recent", return_value=[]))

    async def test_folder_recent_and_cancel(self):
        app = Picker()
        with patch("cdesk.projects.github") as gh:
            async with app.run_test(size=(112, 32)) as pilot:
                original = Path.cwd()
                await pilot.click("#folder")
                self.assertIsInstance(app.screen, Projects)
                await pilot.press("escape")
                self.assertEqual(Path.cwd(), original)
                await pilot.press("alt+1")
                app.screen.query_one(Input).value = str(self.root)
                await pilot.press("enter")
                self.assertEqual(Path.cwd(), self.root)
                self.assertEqual(app.project, self.root)
                self.assertEqual(folders(), [self.root])
                self.assertFalse(app.query_one("#entries").display)
                await pilot.press("alt+h")
                await pilot.resize_terminal(52, 18)
                await pilot.click("#recent")
                await pilot.press("enter")
                self.assertEqual(folders(), [self.root])
                gh.assert_not_called()

    async def test_github_needs_explicit_new_destination(self):
        app = Picker()
        with patch("cdesk.projects.github", return_value=b'[{"nameWithOwner":"org/demo"}]') as gh:
            async with app.run_test() as pilot:
                await pilot.press("alt+3")
                await app.workers.wait_for_complete()
                await pilot.press("enter")
                self.assertEqual(app.screen.repo, "org/demo")
                self.assertEqual(gh.call_count, 1)
                app.screen.query_one(Input).value = str(self.root)
                await pilot.press("enter")
                await app.workers.wait_for_complete()
                self.assertEqual(gh.call_count, 1)
                dest = self.root / "new folder"
                gh.side_effect = lambda *args: dest.mkdir()
                app.screen.query_one(Input).value = str(dest)
                await pilot.press("enter")
                await app.workers.wait_for_complete()
                await pilot.pause()
                gh.assert_called_with("repo", "clone", "org/demo", str(dest))
                self.assertEqual(Path.cwd(), dest)

    def test_names_and_bounded_history(self):
        for name in ("-flag/demo", "bad", "../escape", "org/..", "org/tool & more"):
            self.assertFalse(valid_repo(name))
        for n in range(16):
            remember(self.root / str(n))
        self.assertEqual(len(folders()), 12)
        with self.assertRaises(ValueError):
            clone("org/demo", self.root)
