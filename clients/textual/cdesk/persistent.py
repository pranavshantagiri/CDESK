"""Explicit persistent launches. Regular Enter and Ctrl+N stay independent of Rust."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

from .sessions import launch_command


def daemon_path():
    # Resolve relative to the project venv, never the user's current workspace.
    return Path(sys.prefix).parent / "target" / "debug" / "cdeskd.exe"


def start_host(exe, action, profile):
    operation, value = action
    if operation == "attach":
        host = value
    elif operation in {"new", "resume", "shell"}:
        if operation == "shell":
            command = [Path(os.environ["SystemRoot"]) / "System32" / "cmd.exe", "/d"]
            options = {}
        else:
            command, options = launch_command(profile, value)
            native = shutil.which("claude.exe")
            if not native:
                raise FileNotFoundError("Persistent terminals require native claude.exe on PATH.")
            command[0] = native
        # A shell wrapper may select another account or require an interactive prompt.
        # Use the native executable and pin the selected folder for this host only.
        options["env"] = dict(os.environ, CLAUDE_CONFIG_DIR=str(profile.home))
        result = subprocess.run(
            [exe, "start", *command], **options,
            capture_output=True, text=True, timeout=25,
        )
        if result.returncode:
            raise ValueError(result.stderr.strip() or "The terminal could not start.")
        host = result.stdout.strip()
    else:
        raise ValueError("Unknown terminal action.")
    if not host.isascii() or not host.isdecimal() or not 0 < int(host) <= 0xFFFFFFFF:
        raise ValueError("Invalid terminal ID.")
    return host


def connect(exe, action, profile):
    host = start_host(exe, action, profile)
    print(f"Terminal #{host}   Ctrl+] detaches. Reconnect with F7.", flush=True)
    return subprocess.run([exe, "attach", host]).returncode
