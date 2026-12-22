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
ONBOARDING = (b"Welcome", b"Dark mode", b"Syntax theme", b"Light mode")


def run(*args, data=None, exe=EXE, **options):
    result = subprocess.run([exe, *args], input=data, capture_output=True, timeout=30,
                            check=True, **options)
    return result.stdout


def observe(host, expected, timeout=25, *, exe=EXE, offset=0):
    tail = b""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        frame = run("read", host, str(offset), exe=exe)
        header, _, body = frame.partition(b"\n")
        start, end, _ = header.split()
        if int(start) != offset:
            tail = b""
        offset = int(end)
        # A richer screen can span several 64 KiB ConPTY frames. Keep enough
        # overlap to match labels and escape sequences split across reads.
        window = tail + body
        tail = window[-1024:]
        plain = re.sub(rb"\x1b\[[0-9;?]*[a-zA-Z]", b"", window)
        targets = expected if isinstance(expected, tuple) else (expected,)
        if any(target in plain for target in targets):
            return
        if body:
            continue
        if b"exit=" in header:
            break
        time.sleep(.15)
    raise RuntimeError(f"Did not observe {expected!r} in test terminal {host}")


def exercise(work, native):
    # The outer ConPTY drives keyboard input only. Its separate executable
    # keeps the simulated console itself out of the real F7 terminal list.
    driver = shutil.copy2(EXE, work / "test-console.exe")
    profile = work / "test-profile"
    profile.mkdir()
    env = dict(os.environ, USERPROFILE=str(work), HOME=str(work), CLAUDE_CONFIG_DIR=str(profile),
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
    if run("list").strip():
        raise RuntimeError("Run the smoke check when no other CDESK terminals are open.")

    def picker(embedded=False):
        host = run("start", sys.executable, "-m", "cdesk", exe=driver,
                   cwd=work, env=env).decode().strip()
        sessions.append((driver, host))
        observe(host, b"test-profile", exe=driver)
        observe(host, b"No chats yet", exe=driver)
        run("input", host, data=b"\x1b[19~" if embedded else b"\x1b[18~", exe=driver)
        observe(host, b"Hosts" if embedded else b"Existing terminals", exe=driver)
        return host

    try:
        first = picker()
        run("input", first, data=b"\x0e", exe=driver)  # Ctrl+N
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
        sessions.append((EXE, shell))
        observe(shell, b"Welcome")
        print("Claude opened under the temporary profile.", flush=True)
        for attempt in range(2):
            viewer = first
            if attempt:
                viewer = picker()
                observe(viewer, f"#{shell}".encode(), exe=driver)
                if run("list").strip() != f"{shell} running".encode():
                    raise RuntimeError("Cannot safely select a single test session.")
                run("input", viewer, data=b"\r", exe=driver)  # Enter on F7 row
            observe(viewer, f"Terminal #{shell}".encode(), exe=driver)
            observe(viewer, b"Welcome", exe=driver)
            # A fresh redraw after resizing verifies that we aren't just seeing
            # the saved scrollback. No login, prompt or trust confirmation.
            offset = int(run("read", shell).split()[1])
            run("resize", viewer, str(36 + attempt * 4), str(110 + attempt * 8), exe=driver)
            observe(shell, ONBOARDING, offset=offset)
            print(f"Viewer {attempt + 1} saw a live redraw on host #{shell}.", flush=True)
            run("input", viewer, data=b"\x1d", exe=driver)
            for _ in range(50):
                if run("status", viewer, exe=driver).strip() == b"exit=0":
                    break
                time.sleep(.1)
            else:
                raise RuntimeError("Detach failed")
            if run("status", shell).strip() != b"running":
                raise RuntimeError("Claude exited after detach")
            print(f"Viewer {attempt + 1} detached. Original host still running.", flush=True)
        # Reopen the same process in an embedded F8 pane. On shorter screens
        # the welcome heading scrolls off, but the theme choices remain visible.
        viewer = picker(embedded=True)
        run("resize", viewer, "38", "124", exe=driver)
        observe(viewer, f"#{shell}".encode(), exe=driver)
        if run("list").strip() != f"{shell} running".encode():
            raise RuntimeError("Cannot safely select a single test session.")
        run("input", viewer, data=b"\r", exe=driver)
        observe(viewer, ONBOARDING, exe=driver)
        offset = int(run("read", shell).split()[1])
        run("resize", viewer, "44", "135", exe=driver)
        observe(shell, ONBOARDING, offset=offset)
        offset = int(run("read", viewer, exe=driver).split()[1])
        run("input", viewer, data=b"\x1b[19~", exe=driver)
        observe(viewer, b"No chats yet", exe=driver, offset=offset)
        if run("status", shell).strip() != b"running":
            raise RuntimeError("Closing the workstation stopped Claude")
        print("F8 rendered and resized the original Claude process.", flush=True)
    finally:
        for exe, host in reversed(sessions):
            subprocess.run([exe, "stop", host], timeout=10, check=False)
        time.sleep(.6)


if __name__ == "__main__":
    native = shutil.which("claude.exe")
    if not native or not EXE.is_file():
        sys.exit("Requires native Claude Code and a debug build of cdeskd.")
    with TemporaryDirectory(prefix="cdesk-smoke-") as root:
        exercise(Path(root), Path(native))
