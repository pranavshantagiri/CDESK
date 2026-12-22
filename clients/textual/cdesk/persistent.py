"""Explicit persistent launches. Regular Enter and Ctrl+N stay independent of Rust."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

from .sessions import launch_command


def daemon_path():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).with_name("cdeskd.exe")
    bundled = Path(__file__).with_name("cdeskd.exe")
    if bundled.is_file():
        return bundled
    # Resolve relative to the project venv, never the user's current workspace.
    return Path(sys.prefix).parent / "target" / "debug" / "cdeskd.exe"


def start_host(exe, action, profile):
    operation, value = action
    directory = None
    if operation == "tree":
        from .isolation import validate_launch
        tree, value = value
        directory = validate_launch(Path.cwd(), tree)
        operation = "shell" if value is None else "model"
    if operation == "attach":
        host = value
    elif operation in {"new", "resume", "shell", "model"}:
        if operation == "model":
            from .models import model_command
            command, options = model_command(value, profile)
        elif operation == "shell":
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
        if operation != "model":
            options["env"] = dict(os.environ, CLAUDE_CONFIG_DIR=str(profile.home))
        if directory is not None:
            options["cwd"] = directory
            options["env"] = {k: v for k, v in options.get("env", os.environ).items()
                              if not k.upper().startswith("GIT_")}
        result = subprocess.run(
            [exe, "start", *command], **options,
            # Cold starts can take longer than the daemon handshake itself.
            capture_output=True, text=True, timeout=90,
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
    if action[0] == "model" and not exe.is_file():
        from .models import model_command
        command, options = model_command(action[1], profile)
        return subprocess.run(command, **options).returncode
    host = start_host(exe, action, profile)
    print(f"Terminal #{host}   Ctrl+] detaches. Reconnect with F7.", flush=True)
    return subprocess.run([exe, "attach", host]).returncode
