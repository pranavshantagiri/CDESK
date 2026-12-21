"""Explicit foreground recording. Normal launches never import this module."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from time import monotonic

from . import measure, recorder
from .models import model_command

SAMPLE_SECONDS = 5


def claude_settings():
    # Use absolute executables and isolated imports even inside a project
    # containing its own Python modules. No user/model input enters the command.
    def literal(path):
        return "'" + str(path).replace("'", "''") + "'"

    command = "& " + literal(sys.executable)
    if getattr(sys, "frozen", False):
        command += " --record-hook"
    else:
        command += " -I " + literal(Path(recorder.__file__).resolve()) + " hook"
    handler = {"type": "command", "shell": "powershell", "command": command, "timeout": 5}
    return json.dumps({"hooks": {event: [{"hooks": [handler]}]
                                for event in ("PostToolUse", "PostToolUseFailure")}})


def run_recorded(spec, profile):
    if spec == "shell":
        command = [Path(os.environ["SystemRoot"]) / "System32" / "cmd.exe", "/d"]
        options = {}
    else:
        command, options = model_command(spec, profile)
    client = spec.partition(":")[0]
    if client == "claude":
        command = [*command, "--settings", claude_settings()]
    sid = recorder.create(client)
    options["env"] = dict(options.get("env", os.environ), CDESK_RECORDING=sid)
    cwd = Path.cwd()
    failed = False

    def save(kind, **fields):
        nonlocal failed
        if failed:
            return
        try:
            recorder.emit(sid, kind, **fields)
        except (sqlite3.Error, ValueError, OSError):
            failed = True
            print("Recording interrupted. The client can continue.", file=sys.stderr)

    def checkpoint():
        state = measure.snapshot(cwd)
        if state:
            save("git", **state)
        else:
            save("error", stage="git")

    checkpoint()
    print("Recording metadata only. Exit the client to finish, then reopen Ctrl+T.", flush=True)
    started = monotonic()
    try:
        child = subprocess.Popen(command, **options)
    except (OSError, ValueError, subprocess.SubprocessError):
        save("error", stage="launch")
        raise

    save("launch", pid=child.pid)
    previous = None
    interval = 1
    while True:
        try:
            if not failed:
                sample = measure.resources(child.pid)
                if sample and sample != previous:
                    save("resource", **sample)
                    previous = sample
            code = child.wait(timeout=interval)
            break
        except subprocess.TimeoutExpired:
            interval = SAMPLE_SECONDS
            continue
        except KeyboardInterrupt:
            # The foreground client receives the same console signal.
            continue
    duration = int((monotonic() - started) * 1000)
    if not failed:
        checkpoint()
        save("exit", code=code, duration_ms=duration)
    return code
