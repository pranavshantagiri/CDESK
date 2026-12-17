"""On-demand Git isolation for trusted local repositories."""
from dataclasses import dataclass
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess

from .review import git_output


@dataclass(frozen=True)
class Tree:
    agent: str
    path: Path
    branch: str
    head: str
    base: str
    locked: bool
    target: str = ""


def _git(cwd, *args, preview=False, check=True):
    exe = shutil.which("git")
    if not exe:
        raise ValueError("Install Git for worktree support.")
    env = {key: val for key, val in os.environ.items() if not key.upper().startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    cmd = [exe, "--no-pager", "--no-optional-locks", "-c", "core.fsmonitor=false",
           "-c", "core.quotePath=false", *args]
    if preview:
        return git_output(cmd, cwd, env)
    result = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True,
                            stdin=subprocess.DEVNULL, timeout=60)
    if not check:
        return result.returncode
    if result.returncode:
        error = result.stderr.decode("utf8", "replace").strip().splitlines()
        raise ValueError(error[0][:240] if error else "Git failed. Refresh the worktree list.")
    return result.stdout.decode("utf8").rstrip("\r\n")


def discover(cwd):
    return _checkout(cwd)[0]


def _checkout(cwd):
    root, admin = _git(cwd, "rev-parse", "--show-toplevel", "--absolute-git-dir").splitlines()
    return Path(root).resolve(), Path(admin).resolve()


def _folder():
    return Path.home() / ".codex" / "worktrees"


def trees(cwd):
    return overview(cwd)[1]


def overview(cwd):
    root = discover(cwd)
    return root, _list(root)


def _list(root):
    records = _git(root, "worktree", "list", "--porcelain", "-z").split("\0\0")
    result = []
    for i, record in enumerate(records):
        fields = {field.partition(" ")[0]: field.partition(" ")[2]
                  for field in record.split("\0")}
        if i == 0:
            if Path(fields["worktree"]).resolve() != root:
                raise ValueError("Open the main checkout to manage worktrees.")
            target = fields.get("branch", "").removeprefix("refs/heads/")
            base = fields.get("HEAD", "")
            if not target or not base.strip("0"):
                raise ValueError("Check out a branch with a commit first.")
            continue
        branch = fields.get("branch", "").removeprefix("refs/heads/")
        match = re.fullmatch(r"codex/cdesk-([A-Za-z0-9][A-Za-z0-9-]{0,39})-([0-9a-f]{12})", branch)
        if not match or "prunable" in fields:
            continue
        path = _folder() / branch.split("/")[1] / root.name
        if Path(fields["worktree"]) != path or path.resolve() != path or not path.is_dir():
            continue
        result.append(Tree(match[1], path, branch, fields["HEAD"], base,
                           "locked" in fields, target))
    return result


def create(cwd, agent):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,39}", agent):
        raise ValueError("Use 1-40 letters, digits or hyphens. Start with a letter or digit.")
    root, common = _checkout(cwd)
    if any(t.agent.casefold() == agent.casefold() for t in _list(root)):
        raise ValueError("That agent already has a worktree.")
    name = f"cdesk-{agent}-{secrets.token_hex(6)}"
    branch = "codex/" + name
    path = _folder() / name / root.name
    if path.resolve() != path or path.parent.exists() or root in path.parents:
        raise ValueError("Cannot allocate a separate worktree folder.")
    _git(root, "worktree", "add", "-b", branch, str(path), "HEAD")
    marker = _marker(common, path)
    with marker.open("x", encoding="ascii") as stream:
        stream.write(branch)
    for tree in _list(root):
        if tree.branch == branch:
            return tree
    raise ValueError("Worktree changed during creation. Check git worktree list.")


def _marker(common, path):
    actual, gitdir = _checkout(path)
    if actual != path or gitdir.parent != common / "worktrees":
        raise ValueError("Worktree belongs to another repository.")
    return gitdir / "cdesk-agent"


def _validate(cwd, tree, mutate=False):
    root, common = _checkout(cwd)
    if tree not in _list(root):
        raise ValueError("Worktree or branch changed. Refresh and inspect again.")
    marker = _marker(common, tree.path)
    if not marker.is_file() or marker.read_text(encoding="ascii") != tree.branch:
        raise ValueError("This checkout is not managed by CDESK.")
    if mutate and tree.locked:
        raise ValueError("This worktree is locked.")
    return root


def validate_launch(cwd, tree):
    _validate(cwd, tree, True)
    return tree.path


def _conflicts(root, tree):
    code = _git(root, "merge-tree", "--write-tree", tree.base, tree.head, check=False)
    if code not in (0, 1):
        raise ValueError("Cannot check conflicts. Use Git 2.38 or newer and related branches.")
    return code == 1


def _status(path, ignored=True):
    return _git(path, "status", "--porcelain=v1", *(["--ignored"] if ignored else []), "--untracked-files=normal",
                "--ignore-submodules=none", preview=True)


def inspect_tree(cwd, tree):
    root = _validate(cwd, tree)
    conflict = _conflicts(root, tree)
    flags = ["diff", "--no-color", "--no-ext-diff", "--no-textconv"]
    committed = _git(root, *flags, tree.base + "..." + tree.head, "--", preview=True)
    pending = _git(tree.path, *flags, "HEAD", "--", preview=True)
    status = _status(tree.path)
    state = "Merge conflict detected" if conflict else "No committed merge conflicts detected"
    return (f"{state} against {tree.target}\nStatus including ignored files\n{status or 'Clean'}\n"
            f"Committed changes\n{committed or 'None'}\nPending changes\n{pending or 'None'}")


def _clean(path, ignored=True):
    if _status(path, ignored):
        raise ValueError("Workspace has pending, untracked or ignored files. Review them first.")
    gitdir = Path(_git(path, "rev-parse", "--absolute-git-dir"))
    if any((gitdir / name).exists() for name in (
            "MERGE_HEAD", "REVERT_HEAD", "CHERRY_PICK_HEAD", "rebase-merge", "rebase-apply",
            "sequencer", "BISECT_START", "index.lock")):
        raise ValueError("Finish the active Git operation first.")


def merge(cwd, tree):
    root = _validate(cwd, tree, True)
    _clean(tree.path, ignored=False)
    _clean(root, ignored=False)
    if _conflicts(root, tree):
        raise ValueError("Merge conflict detected. Resolve on the agent branch first.")
    _validate(root, tree, True)
    _git(root, "merge", "--no-edit", "--no-autostash", "--no-overwrite-ignore", tree.head)


def remove(cwd, tree):
    root = _validate(cwd, tree, True)
    _clean(tree.path)
    if _git(root, "merge-base", "--is-ancestor", tree.head, tree.base, check=False):
        raise ValueError("Unmerged commits remain. Integrate them first.")
    _validate(root, tree, True)
    _git(root, "worktree", "remove", str(tree.path))
