"""Optional Windows smoke check. Run with the project venv after building cdeskd."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "target/debug/cdeskd.exe"


def run(*args, data=None, **options):
    result = subprocess.run([EXE, *args], input=data, capture_output=True, timeout=30,
                            check=True, **options)
    return result.stdout


def observe(host, expected, timeout=25):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        frame = run("read", host)
        header, _, body = frame.partition(b"\n")
        plain = re.sub(rb"\x1b\[[0-9;?]*[a-zA-Z]", b"", body)
        if expected in plain:
            return
        if b"exit=" in header:
            break
        time.sleep(.15)
    raise RuntimeError(f"Did not observe {expected!r} in test terminal {host}")


def exercise(work, native):
    profile = work / "test-profile"
    profile.mkdir()
    env = dict(os.environ, CLAUDE_CONFIG_DIR=str(profile),
               CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
               PATH=str(native.parent) + os.pathsep + os.environ["PATH"],
               PYTHONPATH=str(ROOT / "clients/textual"))
    for name in list(env):
        if name.startswith(("ANTHROPIC_", "CLAUDE_CODE_OAUTH_", "CLAUDE_CODE_USE_")):
            del env[name]
    # Abort if a shell wrapper would select a real profile.
    subprocess.run([sys.executable, "-c",
                    "from cdesk.sessions import active_profile; import sys; "
                    "sys.exit(str(active_profile().home) != sys.argv[1])", str(profile)],
                   check=True, env=env, cwd=work)
    sessions = []

    def start(*command):
        host = run("start", *command, cwd=work, env=env).decode().strip()
        sessions.append(host)
        return host

    try:
        picker = start(sys.executable, "-m", "cdesk")
        observe(picker, b"test-profile")
        observe(picker, b"No sessions")
        run("input", picker, data=b"\x1b[18~")  # F7
        observe(picker, b"Existing terminals")
        run("input", picker, data=b"\x0e")  # Ctrl+N
        for _ in range(100):
            rows = run("list", "--details").decode().splitlines()
            matches = [line.split()[0] for line in rows if line.casefold().endswith(
                f"\tclaude.exe\t{profile.name}\t{work}".casefold())]
            if len(matches) == 1:
                break
            time.sleep(.15)
        else:
            raise RuntimeError("No isolated Claude host started from F7")
        shell = matches[0]
        sessions.append(shell)
        observe(shell, b"Welcome")
        print("Claude opened under the temporary profile.", flush=True)
        for attempt in range(2):
            viewer = picker if attempt == 0 else start(EXE, "attach", shell)
            observe(viewer, b"Welcome")
            run("input", viewer, data=b"\x1d")
            for _ in range(50):
                if run("status", viewer).strip() == b"exit=0":
                    break
                time.sleep(.1)
            else:
                raise RuntimeError("Detach failed")
            if run("status", shell).strip() != b"running":
                raise RuntimeError("Claude exited after detach")
            print(f"Viewer {attempt + 1} detached. Original host still running.", flush=True)
    finally:
        for host in reversed(sessions):
            subprocess.run([EXE, "stop", host], timeout=10, check=False)
        time.sleep(.6)


if __name__ == "__main__":
    native = shutil.which("claude.exe")
    if not native or not EXE.is_file():
        sys.exit("Requires native Claude Code and a debug build of cdeskd.")
    with TemporaryDirectory(prefix="cdesk-smoke-") as root:
        exercise(Path(root), Path(native))
