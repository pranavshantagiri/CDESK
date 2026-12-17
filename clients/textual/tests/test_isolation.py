from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from cdesk.isolation import create, discover, inspect_tree, merge, remove, trees, validate_launch


def git(path, *args):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    subprocess.run(["git", *args], cwd=path, env=env, stdout=subprocess.DEVNULL, check=True)


def commit(path, name, content):
    (path / name).write_text(content)
    git(path, "add", name)
    git(path, "commit", "-qm", "fixture")


class IsolationTest(TestCase):
    def setUp(self):
        tmp = self.enterContext(TemporaryDirectory())
        home = Path(tmp).resolve()
        self.enterContext(patch("cdesk.isolation._folder", return_value=home / "test trees"))
        self.root = home / "demo repo"
        self.root.mkdir()
        git(self.root, "init", "-q", "-b", "main")
        for key, value in [("user.name", "Fixture"), ("user.email", "test@example.invalid"),
                           ("commit.gpgSign", "false"), ("core.hooksPath", str(home / "nohooks"))]:
            git(self.root, "config", key, value)
        commit(self.root, ".gitignore", "*.tmp\n")

    def test_three_workers(self):
        root = self.root
        workers = [create(root, name) for name in ("one", "two", "three")]
        (root / "generated.tmp").write_text("ignored")
        self.assertEqual(validate_launch(root, workers[0]), workers[0].path)
        with ThreadPoolExecutor(max_workers=3) as pool:
            jobs = [pool.submit(commit, t.path, t.agent, "worker " + t.agent) for t in workers]
            for job in jobs:
                job.result()
        for tree in workers:
            self.assertEqual(discover(tree.path), tree.path)
            self.assertFalse((root / tree.agent).exists())
            self.assertEqual(sum((tree.path / t.agent).exists() for t in workers), 1)
        with self.assertRaises(ValueError):
            merge(root, workers[0])
        for _ in workers:
            tree = trees(root)[0]
            self.assertIn("+worker " + tree.agent, inspect_tree(root, tree))
            with self.assertRaisesRegex(ValueError, "Unmerged"):
                remove(root, tree)
            merge(root, tree)
            self.assertEqual((root / tree.agent).read_text(), "worker " + tree.agent)
            remove(root, next(t for t in trees(root) if t.agent == tree.agent))
            self.assertFalse(tree.path.exists())
        self.assertEqual(trees(root), [])
        self.assertEqual((root / "generated.tmp").read_text(), "ignored")

    def test_conflict_preflight(self):
        root = self.root
        tree = create(root, "editor")
        commit(tree.path, "shared", "theirs")
        commit(root, "shared", "ours")
        tree = trees(root)[0]
        self.assertIn("Merge conflict", inspect_tree(root, tree))
        with self.assertRaisesRegex(ValueError, "conflict"):
            merge(root, tree)
        self.assertEqual((root / "shared").read_text(), "ours")
        self.assertFalse((root / ".git/MERGE_HEAD").exists())

    def test_refuse_unmanaged_locked_or_dirty(self):
        root = self.root
        for name in ["../bad", "-b", "a/b", ""]:
            with self.assertRaises(ValueError):
                create(root, name)
        tree = create(root, "agent")
        with self.assertRaises(ValueError):
            create(root, "Agent")
        with self.assertRaises(ValueError):
            remove(root, replace(tree, path=root))
        git(root, "worktree", "lock", str(tree.path))
        with self.assertRaisesRegex(ValueError, "locked"):
            remove(root, trees(root)[0])
        git(root, "worktree", "unlock", str(tree.path))
        (tree.path / "secret.tmp").write_text("private")
        with self.assertRaisesRegex(ValueError, "ignored"):
            remove(root, tree)
        (tree.path / ".gitignore").write_text("new pattern")
        review = inspect_tree(root, tree)
        self.assertIn("+new pattern", review)
        self.assertNotIn("private", review)
        self.assertTrue(tree.path.exists())
        gitdir = subprocess.check_output(
            ["git", "rev-parse", "--absolute-git-dir"], cwd=tree.path,
            env={k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")},
        ).decode("utf8").strip()
        (Path(gitdir) / "cdesk-agent").unlink()
        with self.assertRaisesRegex(ValueError, "managed"):
            validate_launch(root, tree)
