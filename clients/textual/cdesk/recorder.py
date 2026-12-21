"""Local, ordered Flight Recorder bus. Only create() initializes storage."""
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import secrets
import sqlite3
import sys

MAX_SESSIONS = 100
MAX_ACTIVITY = 999
MAX_INPUT = 65536
CLIENTS = ("claude", "codex", "opencode", "ollama", "shell", "other")
SCHEMA = {
    "launch": {"pid": int},
    "exit": {"code": int, "duration_ms": int},
    "error": {"stage": ("launch", "monitor", "git", "hook")},
    "git": {"head": str, "dirty": bool, "changed": int},
    "resource": {"cpu_ms": int, "rss_bytes": int},
    "tool": {"tool": ("read", "write", "edit", "command", "test", "search", "other"),
             "status": ("started", "ok", "failed")},
    "usage": {"input_tokens": int, "output_tokens": int, "cost_usd": float,
              "context_used": int, "context_limit": int},
    "window": {"context_used": int, "context_limit": int, "context_output": int,
               "estimated_cost_usd": float},
}


def _path():
    return Path.home() / ".cdesk" / "recordings.sqlite3"


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


@contextmanager
def _db(initialize=False):
    path = _path()
    if initialize:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    uri = path.as_uri() + ("?mode=rwc" if initialize else "?mode=rw")
    with closing(sqlite3.connect(uri, uri=True, timeout=2)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA secure_delete=ON")
        if initialize:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS recordings(
                    id INTEGER PRIMARY KEY, sid TEXT UNIQUE, client TEXT,
                    started TEXT, finished INTEGER DEFAULT 0, count INTEGER DEFAULT 0);
                CREATE TABLE IF NOT EXISTS events(
                    owner INTEGER REFERENCES recordings(id) ON DELETE CASCADE,
                    seq INTEGER, time TEXT, kind TEXT, fields TEXT,
                    PRIMARY KEY(owner,seq)) WITHOUT ROWID;
            """)
        yield db


def create(client):
    if client not in CLIENTS:
        raise ValueError("Unknown client")
    sid = secrets.token_hex(16)
    with _db(True) as db:
        db.execute("INSERT INTO recordings(sid,client,started) VALUES(?,?,?)",
                   (sid, client, _now()))
        db.execute("DELETE FROM recordings WHERE id IN "
                   "(SELECT id FROM recordings ORDER BY id DESC LIMIT -1 OFFSET ?)", (MAX_SESSIONS,))
    return sid


def summaries():
    if not _path().exists():
        return []
    with _db() as db:
        return [{"sid": sid, "client": client, "time": started,
                 "finished": bool(done), "dropped": max(0, count - MAX_ACTIVITY)}
                for sid, client, started, done, count in db.execute(
                    "SELECT sid,client,started,finished,count FROM recordings ORDER BY id DESC")]


def sessions():
    return [row["sid"] for row in summaries()]


def _validate(kind, fields):
    schema = SCHEMA.get(kind)
    if not schema or not fields or (kind == "tool" and "tool" not in fields):
        raise ValueError("Missing event data")
    for key, value in fields.items():
        rule = schema.get(key)
        if rule is int:
            valid = type(value) is int and -(2**31 if key == "code" else 0) <= value < 2**63
        elif rule is float:
            valid = type(value) in (float, int) and 0 <= value <= 1e12 and math.isfinite(value)
        elif rule is bool:
            valid = type(value) is bool
        elif rule is str:
            valid = isinstance(value, str) and re.fullmatch("[0-9a-f]{7,64}", value)
        else:
            valid = isinstance(rule, tuple) and value in rule
        if not valid:
            raise ValueError("Unsupported event field or value")


def emit(sid, kind, **fields):
    _validate(kind, fields)
    with _db() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT id,count FROM recordings WHERE sid=? AND finished=0",
                         (sid,)).fetchone()
        if not row:
            raise ValueError("Recording unavailable or finished")
        owner, count = row
        seq = count + 1
        db.execute("INSERT INTO events VALUES(?,?,?,?,?)",
                   (owner, seq, _now(), kind, json.dumps(fields)))
        terminal = kind == "exit" or (kind == "error" and fields["stage"] == "launch")
        db.execute("UPDATE recordings SET count=?,finished=? WHERE id=?", (seq, terminal, owner))
        if seq > MAX_ACTIVITY:
            # Pin the initial repository snapshot and launch (or first two observations).
            db.execute("DELETE FROM events WHERE owner=? AND seq=?", (owner, seq - MAX_ACTIVITY + 2))


def snapshot(sid):
    if not re.fullmatch("[0-9a-f]{32}", sid):
        raise ValueError("Invalid recording ID")
    with _db() as db:
        db.execute("BEGIN")
        row = db.execute("SELECT id,started,client,count FROM recordings WHERE sid=?", (sid,)).fetchone()
        if not row:
            raise ValueError("Recording unavailable")
        owner, started, client, count = row
        events = [{"time": started, "kind": "start", "fields": {"client": client}}]
        events.extend({"time": time, "kind": kind, "fields": json.loads(fields)}
                      for time, kind, fields in db.execute(
                          "SELECT time,kind,fields FROM events WHERE owner=? ORDER BY seq", (owner,)))
    return {"version": 1, "sid": sid, "dropped": max(0, count - MAX_ACTIVITY), "events": events}


def read(sid):
    return snapshot(sid)["events"]


def export(sid):
    report = snapshot(sid)
    directory = _path().parent / "reports"
    directory.mkdir(mode=0o700, exist_ok=True)
    path = directory / f"{sid}-{secrets.token_hex(6)}.json"
    with path.open("x", encoding="utf8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    return path


def delete(sid):
    with _db() as db:
        db.execute("DELETE FROM recordings WHERE sid=?", (sid,))


def hook():
    sid = os.environ.get("CDESK_RECORDING")
    if not sid:
        return 0
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT + 1)
        if len(raw) > MAX_INPUT:
            return 1
        data = json.loads(raw)
        if not isinstance(data, dict):
            return 1
        if "hook_event_name" in data:
            status = {"PreToolUse": "started", "PostToolUse": "ok",
                      "PostToolUseFailure": "failed"}.get(data["hook_event_name"])
            if not status:
                return 1
            tool = {"Bash": "command", "PowerShell": "command", "Read": "read",
                    "Edit": "edit", "Write": "write",
                    "Grep": "search", "Glob": "search"}.get(data.get("tool_name"), "other")
            emit(sid, "tool", tool=tool, status=status)
        elif data.get("kind") in ("tool", "usage") and isinstance(data.get("fields"), dict):
            emit(sid, data["kind"], **data["fields"])
        elif isinstance(data.get("context_window"), dict):
            # Claude status-line token counts describe the current context.
            # Keep them distinct from cumulative usage and billed amounts.
            window = data["context_window"]
            cost = data.get("cost")
            values = {"context_used": window.get("total_input_tokens"),
                      "context_output": window.get("total_output_tokens"),
                      "context_limit": window.get("context_window_size"),
                      "estimated_cost_usd": cost.get("total_cost_usd") if isinstance(cost, dict) else None}
            emit(sid, "window", **{k: v for k, v in values.items() if v is not None})
        else:
            return 1
        return 0
    except (ValueError, TypeError, RecursionError, OSError, sqlite3.Error):
        return 1


if __name__ == "__main__":
    sys.exit(hook() if sys.argv[1:] == ["hook"] else 1)
