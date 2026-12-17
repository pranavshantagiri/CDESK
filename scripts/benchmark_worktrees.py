"""Time uncached Git worktree UI operations using a disposable repository."""
import argparse
import os
from pathlib import Path
from statistics import median
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from cdesk import isolation


def fixture(home):
    repo = home / "demo repo"
    files = repo / "src"
    files.mkdir(parents=True)
    for n in range(1000):
        (files / f"module{n}.txt").write_bytes(f"line {n}\n".encode())
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    for args in [("init", "-q", "-b", "main"), ("add", "src"),
                 ("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                  "-c", "commit.gpgSign=false", "commit", "-qm", "fixture")]:
        subprocess.run(["git", "-c", "core.autocrlf=false", "-c",
                        f"core.hooksPath={home / 'no-hooks'}", *args],
                       cwd=repo, env=env, check=True, capture_output=True)
    return files


def measure(cwd, tree, count, repeats, extra_discovery):
    for name, operation, args in [
            ("list", isolation.trees, ()),
            ("validate", isolation.validate_launch, (tree,)),
            ("inspect", isolation.inspect_tree, (tree,))]:
        times = []
        calls = []
        for _ in range(repeats):
            with patch.object(subprocess, "Popen", wraps=subprocess.Popen) as launches:
                start = perf_counter()
                root = isolation.discover(cwd) if extra_discovery else cwd
                result = operation(root, *args)
                times.append((perf_counter() - start) * 1000)
                calls.append(launches.call_count)
            if name == "list":
                assert len(result) == count and tree in result
            elif name == "validate":
                assert result == tree.path
            else:
                assert "+edited" in result
        print(f"{count:2} {name:8} median {median(times):.1f} ms "
              f"range {min(times):.1f}-{max(times):.1f} ms subprocesses {calls}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--direct", action="store_true", help="Skip the extra UI discovery call")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("Choose a positive repeat count")
    with TemporaryDirectory() as tmp:
        home = Path(tmp).resolve()
        with patch.object(isolation, "_folder", return_value=home / "worktrees"):
            cwd = fixture(home)
            tree = isolation.create(cwd, "worker1")
            (tree.path / "src/module0.txt").write_bytes(b"edited\n")
            measure(cwd, tree, 1, args.repeats, not args.direct)
            for n in range(2, 21):
                isolation.create(cwd, f"worker{n}")
            measure(cwd, tree, 20, args.repeats, not args.direct)


if __name__ == "__main__":
    main()
