"""Read just enough local Claude history to populate the picker."""
import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID


AUTH_OVERRIDES = (
    "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
    "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR",
    "CLAUDE_CODE_API_KEY_FILE_DESCRIPTOR", "CLAUDE_CODE_USE_BEDROCK",
    "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY",
)


@dataclass(frozen=True)
class Session:
    id: str
    cwd: Path
    title: str
    model: str = ""


@dataclass(frozen=True)
class Profile:
    home: Path
    launcher: str | None
    explicit: bool = False


def accounts():
    default = active_profile()
    home = Path.home()
    native = shutil.which("claude.exe")
    profiles = [default]
    for path in sorted(home.glob(".claude*")):
        if path != home / ".claude" and not path.name.startswith(".claude-"):
            continue
        if path == default.home or not path.is_dir() or path.resolve() != path:
            continue
        if path.name == ".claude" or (path / "projects").is_dir() or (path / "settings.json").is_file():
            profiles.append(Profile(path, native, True))
    return profiles


def shared_histories(profiles):
    """Compare physical directories without opening any transcript."""
    groups = {}
    for profile in profiles:
        root = profile.home / "projects"
        try:
            info = root.stat()
            identity = (info.st_dev, info.st_ino) if info.st_ino else root.resolve()
        except (OSError, RuntimeError):
            continue
        groups.setdefault(identity, set()).add(profile.home)
    return {home for homes in groups.values() if len(homes) > 1 for home in homes}


def shim_home(launcher):
    """Read simple Windows batch assignments without running the launcher."""
    if not launcher or Path(launcher).suffix.lower() not in {".cmd", ".bat"}:
        return None
    with Path(launcher).open(encoding="utf-8-sig", errors="replace") as stream:
        for line in stream:
            match = re.fullmatch(r'@?set\s+"?CLAUDE_CONFIG_DIR=(.*?)"?',
                                 line.strip(), re.IGNORECASE)
            if match:
                value = match[1].strip('"')
                value = re.sub(r"(?i)%userprofile%", lambda _: str(Path.home()), value)
                if "%" not in value and "!" not in value and Path(value).is_absolute():
                    return Path(value)
    return None


def active_profile():
    launcher = shutil.which("claude")
    home = shim_home(launcher) or Path(os.getenv("CLAUDE_CONFIG_DIR") or "~/.claude")
    return Profile(home.expanduser().absolute(), launcher)


def read_session(path):
    # Require the file name and record to agree before handing off to Claude.
    key = path.stem
    if len(key) != 36 or str(UUID(key)) != key:
        return None
    first = fallback = None
    with path.open("rb") as stream:
        for raw in stream.read(256 * 1024).splitlines():
            try:
                row = json.loads(raw)
            except (ValueError, UnicodeError, RecursionError):
                continue
            if not isinstance(row, dict) or row.get("sessionId") != key:
                continue
            if first and row.get("type") == "assistant" and not row.get("isSidechain"):
                model = row.get("message")
                name = model.get("model") if isinstance(model, dict) else None
                if isinstance(name, str) and re.fullmatch(r"[a-zA-Z0-9._:/-]{1,75}", name):
                    return Session(key, first.cwd, first.title, name)
            if first:
                continue
            cwd = row.get("cwd")
            if (row.get("type") != "user" or row.get("isSidechain")
                    or not isinstance(cwd, str) or not Path(cwd).is_absolute()):
                continue
            msg = row.get("message")
            content = msg.get("content") if isinstance(msg, dict) else None
            if isinstance(content, list):
                content = next((b.get("text") for b in content
                                if isinstance(b, dict) and b.get("type") == "text"), None)
            if isinstance(content, str) and content.strip():
                title = " ".join(content.split())
                title = "".join(c for c in title if c.isprintable())
                if (row.get("isMeta") or title.startswith(("<", "/resume"))
                        or re.search(r"(?i)\bclaude(?:\.exe)? +--resume\b", title)):
                    fallback = Session(key, Path(cwd), "Untitled chat")
                elif title:
                    first = Session(key, Path(cwd), title[:120])
    return first or fallback


def _candidates(root):
    try:
        with os.scandir(root) as projects:
            for project in projects:
                try:
                    if not project.is_dir():
                        continue
                    with os.scandir(project.path) as files:
                        for entry in files:
                            if len(entry.name) != 42 or not entry.name.lower().endswith(".jsonl"):
                                continue
                            try:
                                if entry.is_file():
                                    yield entry.stat().st_mtime_ns, entry.path
                            except OSError:
                                continue
                except OSError:
                    continue
    except OSError:
        return


def recent(root, cache=None):
    """Keep metadata for the current results only. Never write to the profile."""
    previous = cache.copy() if cache is not None else {}
    if cache is not None:
        cache.clear()
    results = []
    for _, filename in sorted(_candidates(root), reverse=True):
        path = Path(filename)
        try:
            # Windows directory entries omit file identity. Recheck the shortlist
            # so a same-size replacement cannot reuse a stale cached summary.
            stat = path.stat()
            key = (stat.st_mtime_ns, path, stat.st_size, stat.st_ino)
            session = previous[key] if key in previous else read_session(path)
        except (ValueError, OSError):
            continue
        if session:
            if cache is not None:
                cache[key] = session
            results.append(session)
            if len(results) == 50:
                break
    return results


def require_workspace(session):
    if not session.cwd.is_dir():
        raise FileNotFoundError(f"Workspace unavailable: {session.cwd}")


def launch_command(profile, session=None):
    options = {}
    if profile.explicit:
        if not profile.launcher:
            raise FileNotFoundError("Switching accounts requires claude.exe on PATH.")
        if profile not in accounts():
            raise ValueError("Profile or launcher changed. Reopen Accounts.")
        if any(os.getenv(key) for key in AUTH_OVERRIDES):
            raise ValueError("An authentication override is active. Use a clean shell to switch accounts.")
        options["env"] = dict(os.environ, CLAUDE_CONFIG_DIR=str(profile.home))
    elif profile != active_profile():
        raise ValueError("Claude profile changed. Reopen CDESK to reload sessions.")
    executable = profile.launcher
    if not executable:
        raise FileNotFoundError("Claude Code was not found on PATH.")
    command = [executable]
    if session:
        require_workspace(session)
        command.extend(["--resume", str(UUID(session.id))])
        options["cwd"] = session.cwd
    return command, options


def launch(profile, session=None):
    command, options = launch_command(profile, session)
    return subprocess.run(command, **options).returncode


def resume(session, expected=None):
    return launch(expected or active_profile(), session)
