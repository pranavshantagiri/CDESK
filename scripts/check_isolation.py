"""End-to-end worktree test against a disposable repository and real Windows hosts."""
import asyncio
from contextlib import chdir
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

from check_workstation import Picker, Workstation, Profile, daemon_path, wait_for
from cdesk.isolation import trees, inspect_tree, merge, remove
from cdesk.trees import Trees, check_running_hosts


def main():
    exe = daemon_path()
    with TemporaryDirectory(prefix="cdesk checkout ") as tmp:
        home = Path(tmp).resolve()
        root = home / "demo"
        root.mkdir()
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        with (chdir(root), patch.dict(os.environ, env, clear=True),
              patch("cdesk.isolation._folder", return_value=home / "trees"),
              patch("cdesk.__main__.active_profile", return_value=Profile(home, None)),
              patch("cdesk.__main__.shortcuts", return_value={})):
            def git(*args):
                subprocess.run(["git", *args], check=True, timeout=20)

            git("init", "-q", "-b", "main")
            git("config", "user.name", "Fixture")
            git("config", "user.email", "fixture@example.invalid")
            git("commit", "--allow-empty", "-qm", "root")
            asyncio.run(exercise(root, exe))
            for name in ("red", "blue", "green"):
                tree = next(t for t in trees(root) if t.agent == name)
                assert f"+{name}" in inspect_tree(root, tree)
                merge(root, tree)
                assert (root / f"{name}.txt").read_text().strip() == name
                remove(root, next(t for t in trees(root) if t.agent == name))
            assert not trees(root)
            print("Reviewed, integrated and cleaned up all three branches", flush=True)


async def exercise(root, exe):
    app = Picker()
    created = {}
    try:
        async with app.run_test(size=(144, 38)) as pilot:
            for name in ("red", "blue", "green"):
                await pilot.press("ctrl+o")
                await app.workers.wait_for_complete()
                assert isinstance(app.screen, Trees)
                await pilot.press("n", *name, "enter")
                await app.workers.wait_for_complete()
                tree = app.screen.selected()
                assert tree and tree.agent == name
                await pilot.press("f2")
                await wait_for(lambda: isinstance(app.screen, Workstation)
                               and app.screen.current and app.screen.current not in created,
                               "Launched " + name)
                created[app.screen.current] = tree
                try:
                    await asyncio.to_thread(check_running_hosts, tree)
                except ValueError as exc:
                    assert "#" + app.screen.current in str(exc)
                else:
                    raise RuntimeError("Missing active terminal guard")
            assert len(app.screen.views) == 3
            for host, tree in created.items():
                name = tree.agent
                line = f"echo {name}>{name}.txt && git add {name}.txt && git commit -qm {name}\r"
                subprocess.run([exe, "input", host], input=line.encode(), check=True, timeout=10)
            for tree in created.values():
                await wait_for(lambda: subprocess.check_output(
                    ["git", "log", "-1", "--format=%s"], cwd=tree.path, timeout=8
                ).strip() == tree.agent.encode(), "Committed " + tree.agent)
                assert [p.name for p in tree.path.glob("*.txt")] == [tree.agent + ".txt"]
            assert not list(root.glob("*.txt"))
            await pilot.press("f8")
    finally:
        for host in created:
            subprocess.run([exe, "stop", host], check=True, timeout=10)
        await asyncio.sleep(1)


if __name__ == "__main__":
    main()
