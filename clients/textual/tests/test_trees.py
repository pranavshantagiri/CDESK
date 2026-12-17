from pathlib import Path
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.app import App

from cdesk.trees import AgentPrompt, TreeReview, Trees, check_running_hosts, isolation


class TreeApp(App):
    profile = None

    def on_mount(self):
        self.push_screen(Trees(Path("repo")), self.exit)


class TreeUITest(IsolatedAsyncioTestCase):
    def setUp(self):
        self.tree = isolation.Tree("a", Path("workspace"), "agent/a", "123", "abc", False, "main")
        self.git = self.enterContext(patch("cdesk.trees.isolation"))
        self.git.overview.return_value = (Path("repo"), [self.tree])
        self.git.create.return_value = self.tree
        self.git.inspect_tree.return_value = "No conflicts\n@@\n+change"

    @patch("cdesk.trees.check_running_hosts")
    async def test_confirm_and_cancel(self, check):
        app = TreeApp()
        async with app.run_test() as pilot:
            await app.workers.wait_for_complete()
            await pilot.press("m", "b", "enter")
            self.assertIsInstance(app.screen, AgentPrompt)
            self.git.merge.assert_not_called()
            await pilot.press("escape", "delete", "escape")
            self.git.remove.assert_not_called()
            await pilot.press("m", "a", "enter")
            await app.workers.wait_for_complete()
            self.git.merge.assert_called_once_with(Path("repo"), self.tree)
            await pilot.press("delete", "a", "enter")
            await app.workers.wait_for_complete()
            self.git.remove.assert_called_once_with(Path("repo"), self.tree)
            check.assert_called_once_with(self.tree)

    @patch("cdesk.trees.daemon_path", return_value=Path(__file__))
    @patch("cdesk.trees.hosts")
    def test_running_host_blocks_cleanup(self, listing, _):
        tree = isolation.Tree("a", Path.cwd(), "branch", "123", "abc", False)
        listing.return_value = [("99", "running", "cmd.exe", "test", str(tree.path / "src"))]
        with self.assertRaisesRegex(ValueError, "#99"):
            check_running_hosts(tree)
        listing.return_value = [("99", "exit=0", "cmd.exe", "test", str(tree.path))]
        check_running_hosts(tree)

    async def test_create_review_and_shell(self):
        app = TreeApp()
        self.git.overview.side_effect = [(Path("repo"), []), (Path("repo"), [self.tree])]
        async with app.run_test() as pilot:
            await app.workers.wait_for_complete()
            await pilot.press("n", "a", "enter")
            await app.workers.wait_for_complete()
            self.git.create.assert_called_once_with(Path("repo"), "a")
            await pilot.press("enter")
            await app.workers.wait_for_complete()
            self.assertIsInstance(app.screen, TreeReview)
            await pilot.press("escape", "f2")
        self.assertEqual(app.return_value, (self.tree, None))

    @patch("cdesk.models.model_command")
    async def test_model(self, _):
        app = TreeApp()
        async with app.run_test() as pilot:
            await app.workers.wait_for_complete()
            await pilot.press("f1", "enter")
        self.assertEqual(app.return_value, (self.tree, "opencode"))

    async def test_failed_refresh_clears_stale_launch_target(self):
        app = TreeApp()
        async with app.run_test() as pilot:
            await app.workers.wait_for_complete()
            self.git.overview.side_effect = ValueError("Repository missing")
            await pilot.press("f5")
            await app.workers.wait_for_complete()
            await pilot.press("f2")
            self.assertIsInstance(app.screen, Trees)
            self.assertIsNone(app.screen.selected())

    @patch("cdesk.isolation.validate_launch")
    def test_launch_worktree_pins_child_only(self, validate):
        from cdesk.persistent import start_host
        from cdesk.sessions import Profile
        import os
        validate.return_value = self.tree.path
        profile = Profile(Path("personal"), None)
        with (patch.dict(os.environ, {"GIT_DIR": "outer", "GIT_INDEX_FILE": "outer-index"}),
              patch("cdesk.models.model_command", return_value=(["client.exe"], {})),
              patch("cdesk.persistent.subprocess.run") as run):
            run.return_value.returncode = 0
            run.return_value.stdout = "64"
            start_host("daemon", ("tree", (self.tree, "codex")), profile)
            self.assertEqual(run.call_args.kwargs["cwd"], self.tree.path)
            self.assertNotIn("GIT_DIR", run.call_args.kwargs["env"])
            self.assertNotIn("GIT_INDEX_FILE", run.call_args.kwargs["env"])
            self.assertEqual(os.environ["GIT_DIR"], "outer")
            validate.side_effect = ValueError("stale")
            with self.assertRaisesRegex(ValueError, "stale"):
                start_host("daemon", ("tree", (self.tree, None)), profile)
            self.assertEqual(run.call_count, 1)
