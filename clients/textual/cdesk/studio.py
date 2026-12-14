"""Read Agent Studio worker state and append orders. Format: agent-studio docs/CONTROL.md."""
import json
import re
import secrets
import time
from pathlib import Path
import tomllib

ACTIONS = ("pause", "resume", "stop", "redirect")
TARGET = re.compile(r"^(all|director|[A-Za-z0-9_.-]{1,80}|(type|dept|project):[a-z0-9-]{1,63})$")
SAFE = re.compile(r"[^A-Za-z0-9_.:-]")
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
RANK = {"running": 0, "redirected": 1, "paused": 2, "stopping": 3, "done": 4, "stopped": 5}
GLYPHS = {"running": "●", "redirected": "↻", "paused": "‖", "stopping": "■", "stopped": "■", "done": "✓"}


def studio_path():
    """~/.cdesk/studio.toml may set path = '...'. Otherwise use ~/Desktop/agent-studio."""
    config = Path.home() / ".cdesk" / "studio.toml"
    try:
        path = tomllib.loads(config.read_text(encoding="utf-8-sig")).get("path")
        if isinstance(path, str) and path.strip():
            return Path(path).expanduser()
    except (OSError, ValueError):
        pass
    return Path.home() / "Desktop" / "agent-studio"


def _json(path, default=None):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else default
    except (OSError, ValueError, RecursionError):
        return default


def _tail(path, limit):
    try:
        lines = path.read_text(encoding="utf-8").splitlines()[-limit:]
    except (OSError, ValueError):
        return []
    out = []
    for line in lines:
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            out.append(value)
    return out


def workers(studio, max_age_h=24, now=None):
    folder = Path(studio) / ".runtime" / "workers"
    cutoff = (now or time.time()) - max_age_h * 3600
    out = []
    if folder.is_dir():
        for path in folder.glob("*.json"):
            worker = _json(path)
            if worker and worker.get("id") and _number(worker.get("last_ts")) >= cutoff:
                out.append(worker)
    return sorted(out, key=lambda w: (RANK.get(w.get("state"), 9), -_number(w.get("started"))))


def _number(value):
    return value if isinstance(value, (int, float)) else 0


def safe_id(value):
    return SAFE.sub("_", str(value))[:80] or "unknown"


def activity(studio, wid, limit=20):
    return _tail(Path(studio) / ".runtime" / "workers" / f"{safe_id(wid)}.jsonl", limit)


def channel(studio, project, limit=5):
    if not project or not SLUG.match(str(project)):
        return []
    return _tail(Path(studio) / "projects" / project / ".studio" / "channel.jsonl", limit)


def department_host(studio, worker):
    """Return the cdeskd host id recorded for a department worker, or None."""
    name = worker.get("dept") or str(worker.get("id", "")).removeprefix("dept-")
    if worker.get("kind") != "department" or not name:
        return None
    projects = Path(studio) / "projects"
    project = worker.get("project")
    if project and SLUG.match(str(project)):
        candidates = [projects / project]
    else:
        candidates = sorted(p for p in projects.glob("*") if p.is_dir()) if projects.is_dir() else []
    for folder in candidates:
        entry = (_json(folder / ".studio" / "departments.json") or {}).get(name)
        host = str(entry.get("host", "")) if isinstance(entry, dict) else ""
        if host.isascii() and host.isdecimal() and 0 < int(host) <= 0xFFFFFFFF:
            return host
    return None


def order(studio, target, action, message=""):
    target = (target or "").strip()
    message = (message or "").strip()
    if action not in ACTIONS:
        raise ValueError(f"action must be one of {', '.join(ACTIONS)}")
    if not TARGET.match(target):
        raise ValueError("Invalid order target")
    if action == "redirect" and not message:
        raise ValueError("A redirect needs a message")
    entry = {"seq": secrets.token_hex(6), "ts": time.time(), "target": target,
             "action": action, "message": message[:4000], "by": "cdesk"}
    path = Path(studio) / ".runtime" / "control.jsonl"
    with path.open("a", encoding="utf-8") as stream:  # append only, never rewrite
        stream.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def ago(ts, now=None):
    seconds = max(0, int((now or time.time()) - _number(ts)))
    if seconds < 120:
        return f"{seconds}s ago"
    if seconds < 7200:
        return f"{seconds // 60}m ago"
    return f"{seconds // 3600}h ago"
