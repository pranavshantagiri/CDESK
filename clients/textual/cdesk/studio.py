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


# ---- v2: spend, budgets, receipts (docs/CONTROL.md "v2 additions"). All optional.
def usage_summary(studio):
    """Parsed .runtime/usage-summary.json, or {} when missing or malformed."""
    data = _json(Path(studio) / ".runtime" / "usage-summary.json", {})
    return data if isinstance(data.get("total_usd", 0), (int, float)) else {}


def worker_usd(studio, worker, summary=None):
    """Estimated USD for one worker from the summary, else its usage file, else None."""
    wid = str(worker.get("id", ""))
    by_worker = (summary if summary is not None else usage_summary(studio)).get("by_worker")
    value = by_worker.get(wid) if isinstance(by_worker, dict) else None
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        value = (_json(Path(studio) / ".runtime" / "usage" / f"{safe_id(wid)}.json") or {}).get("usd")
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def money(value):
    return f"${value:.2f}" if value >= 0.01 or value == 0 else "<$0.01"


def budget_events(studio, limit=200):
    return [e for e in _tail(Path(studio) / ".runtime" / "budget.jsonl", limit)
            if isinstance(e.get("usd"), (int, float)) and isinstance(e.get("limit"), (int, float))]


def budget_matches(worker, event):
    target = str(event.get("target") or "")
    return (target in ("all", "run") or target == worker.get("id")
            or target == f"project:{worker.get('project')}" or target == f"dept:{worker.get('dept')}"
            or (event.get("scope") == "project" and target == worker.get("project"))
            or (event.get("scope") == "department" and target == worker.get("dept")))


def worker_budget(worker, events):
    """Latest budget event concerning this worker, or None."""
    for event in reversed(events):
        if budget_matches(worker, event):
            return event
    return None


def budget_banner(events, now=None):
    """Red banner text for the newest 'limit' event in the last hour, else ''."""
    cutoff = (now or time.time()) - 3600
    hits = [e for e in events if e.get("level") == "limit" and _number(e.get("ts")) >= cutoff]
    if not hits:
        return ""
    e = hits[-1]
    more = f" (+{len(hits) - 1} more)" if len(hits) > 1 else ""
    return (f"Paused by budget: {e.get('target') or e.get('scope') or '?'} "
            f"(${e['usd']:.2f} / ${e['limit']:.2f}){more} — press r on it or R to resume")


def receipts(studio, worker, limit=5):
    """Last shell receipts: the worker file's list, else 'result' events from its activity."""
    items = worker.get("receipts")
    if not isinstance(items, list) or not items:
        items = [{"ts": e.get("ts"), "cmd": e.get("text"), "exit": e.get("exit"), "out": e.get("out")}
                 for e in activity(studio, worker.get("id"), 200) if e.get("event") == "result"]
    return [i for i in items if isinstance(i, dict)][-limit:]


def mark(code):
    if isinstance(code, int) and not isinstance(code, bool):
        return ("✓", "green") if code == 0 else ("✗", "red")
    return "?", "yellow"


def last_line(text):
    lines = [x.strip() for x in str(text or "").splitlines() if x.strip()]
    return lines[-1][:120] if lines else ""


def header(rows, summary):
    """One-line status: spend, counts by state, workers held for redirect."""
    parts = []
    if isinstance(summary.get("total_usd"), (int, float)):
        parts.append(f"≈ {money(summary['total_usd'])} API-equivalent")
    counts = {}
    for w in rows:
        counts[w.get("state")] = counts.get(w.get("state"), 0) + 1
    parts += [f"{counts[s]} {s}" for s in RANK if counts.get(s)]
    if counts.get("redirected"):
        parts.append(f"↻ {counts['redirected']} waiting for new instructions")
    return "   ·   ".join(parts)
