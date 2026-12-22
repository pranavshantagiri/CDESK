"""Verify Alt+M with a fresh Claude profile, without logging in or submitting input."""
import asyncio
from contextlib import chdir
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

from check_workstation import Picker, ROOT, Workstation, wait_for
from cdesk.sessions import active_profile

EXE = ROOT / "target/release/cdeskd.exe"


async def exercise(home, native):
    profile = active_profile()
    if profile.home != home / ".claude" or not profile.launcher or Path(profile.launcher).resolve() != native:
        raise RuntimeError("Refusing a launcher outside the isolated test profile")
    app = Picker()
    host = None
    try:
        async with app.run_test(size=(128, 42)) as pilot:
            await pilot.press("alt+m", "enter", "down", "enter")
            desk = app.screen
            if not isinstance(desk, Workstation):
                raise RuntimeError("Agent selector failed to open the workstation")
            await wait_for(lambda: desk.current, "Opened Claude tab")
            host = desk.current
            view = desk.views[host]
            onboarding = ("Welcome", "Dark mode", "Light mode", "Syntax theme")
            await wait_for(lambda: any(k in line for line in view.vt.display for k in onboarding),
                           "Native Claude onboarding visible inside CDESK")
            if desk.launches[host].spec != "claude:sonnet":
                raise RuntimeError("Unexpected model selection")
            await pilot.press("f9")
            if subprocess.check_output([EXE, "status", host], timeout=5).strip() != b"running":
                raise RuntimeError("Detach stopped Claude")
            print("Detached without closing Claude")
    finally:
        if host:
            subprocess.run([EXE, "stop", host], check=True, timeout=10)
            await asyncio.sleep(1)


if __name__ == "__main__":
    client = shutil.which("claude.exe")
    if not client or not EXE.is_file():
        raise SystemExit("Requires native Claude Code and a release build of cdeskd.")
    native = Path(client).resolve()
    with TemporaryDirectory(prefix="CDESK agent check ") as tmp:
        home = Path(tmp).resolve()
        (home / ".claude").mkdir()
        env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT")}
        env.update(HOME=str(home), USERPROFILE=str(home), APPDATA=str(home), LOCALAPPDATA=str(home),
                   TEMP=str(home), TMP=str(home), CLAUDE_CONFIG_DIR=str(home / ".claude"),
                   CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
                   PATH=str(native.parent) + os.pathsep + str(Path(env["SYSTEMROOT"]) / "System32"))
        with (
            patch.dict(os.environ, env, clear=True), chdir(home),
            patch("cdesk.__main__.daemon_path", return_value=EXE),
            patch("cdesk.workstation.hosts", return_value=[]),
        ):
            asyncio.run(exercise(home, native))
