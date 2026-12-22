"""Run under the project venv after cargo build --release. No provider or sign-in required."""
import asyncio
from contextlib import chdir
import json
import os
from pathlib import Path
import sys
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from check_workstation import Picker, Workstation, daemon_path, wait_for
from cdesk.persistent import start_host
from cdesk.sessions import launch_command


def fixture(profile):
    workspace = profile / "café workspace"
    project = profile / "projects" / "fixture"
    project.mkdir(parents=True)
    workspace.mkdir()
    key = str(uuid4())
    (profile / "expected").write_text(key)
    history = project / f"{key}.jsonl"
    history.write_text(json.dumps(dict(sessionId=key, cwd=str(workspace), type="user",
                                       message={"content": profile.name})))
    return history


async def resume(profile, exe):
    app = Picker()
    async with app.run_test() as pilot:
        if profile != app.profile.home:
            await pilot.press("f3", "enter", "down", "enter")
        if app.profile.home != profile:
            raise RuntimeError(f"Expected {profile.name} after switching. Check profile path resolution.")
        if [s.title for s in app.rows] != [profile.name]:
            raise RuntimeError(f"Expected only the fixture session for {profile.name}, found {len(app.rows)}")
        await pilot.press("f7", "ctrl+r")
    if not app.terminal_action or app.terminal_action[0] != "resume":
        raise RuntimeError("F7 did not request resume")
    return start_host(exe, app.terminal_action, app.profile)


async def reopen(host, profile, token):
    app = Picker()
    async with app.run_test(size=(132, 38)) as pilot:
        await pilot.press("f8")
        desk = app.screen
        if not isinstance(desk, Workstation):
            raise RuntimeError("F8 did not open")
        await wait_for(lambda: host in desk.records, "Found test host")
        desk.query_one("#host-list").highlighted = list(desk.records).index(host)
        await pilot.press("enter")
        await wait_for(lambda: desk.current == host, "Attached test host")
        view = desk.views[host]
        await wait_for(lambda: any(f"ready {profile.name}" in row for row in view.vt.display),
                       "Verified profile, resume ID and Unicode working directory")
        await pilot.resize_terminal(109, 31)
        await pilot.press(*token, "enter")
        reply = f"reply {profile.name} {token}"
        await wait_for(lambda: any(reply in row for row in view.vt.display), reply)
        await pilot.press("f9", "f8")
        if host in desk.views:
            raise RuntimeError("Detach left the pane open")


async def embedded(created):
    from cdesk.models import model_command

    def simulated_client(spec, profile):
        # Keep the real CLI argument and per-child environment construction.
        argv, options = model_command(spec, profile)
        program = ("import os,sys;from pathlib import Path;"
                   "print(Path(os.environ['CLAUDE_CONFIG_DIR']).name,*sys.argv[1:]);input()")
        return [argv[0], "-I", "-u", "-c", program, *argv[1:]], options

    app = Picker()
    with patch("cdesk.models.model_command", side_effect=simulated_client):
        async with app.run_test(size=(112, 32)) as pilot:
            for keys, expected in [
                (("alt+m", "down", "enter", "down", "enter"), ".claude-work --model sonnet"),
                (("alt+m", "down", "enter", "down", "down", "enter"), ".claude --model opus"),
            ]:
                await pilot.press(*keys)
                desk = app.screen
                await wait_for(lambda: desk.current and desk.current not in created, "New embedded client")
                created.append(desk.current)
                view = desk.views[desk.current]
                await wait_for(lambda: any(expected in row for row in view.vt.display), expected)
            await pilot.press("alt+m", "end", "enter")
            if desk.current != created[-2] or len(desk.views) != 2:
                raise RuntimeError("Switching profiles lost the first tab")


async def exercise(home):
    exe = daemon_path().parents[1] / "release/cdeskd.exe"
    if not exe.is_file():
        raise RuntimeError("Expected the release daemon")
    profiles = [home / ".claude", home / ".claude-work"]
    histories = [fixture(profile) for profile in profiles]
    before = [path.read_bytes() for path in histories]
    hosts = []
    try:
        for profile in profiles:
            hosts.append(await resume(profile, exe))
        for token in ("first", "again"):
            for host, profile in zip(hosts, profiles):
                await reopen(host, profile, token)
        await embedded(hosts)
        if [path.read_bytes() for path in histories] != before:
            raise RuntimeError("History changed")
    finally:
        for host in hosts:
            subprocess.run([exe, "stop", host], timeout=10, check=True)
        await asyncio.sleep(1)


def which(name, *args, **kwargs):
    if name in ("claude", "claude.exe"):
        return sys.executable
    return None


def command(profile, session):
    # Preserve real argument and environment validation. Insert the offline
    # client script before --resume so native python.exe can run the fixture.
    args, options = launch_command(profile, session)
    args[1:1] = ["-I", "-u", str(Path(__file__).with_name("fixture_daily.py"))]
    return args, options


if __name__ == "__main__":
    with TemporaryDirectory(prefix="cdesk daily ") as tmp:
        home = Path(tmp).resolve()
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT")}
        # Windows runners can supply an 8.3 temp path. The profile picker
        # rejects aliases, so create and discover fixtures under the same root.
        env.update(PATH=str(home) + os.pathsep + str(Path(env["SYSTEMROOT"]) / "System32"),
                   TEMP=str(home), TMP=str(home), USERPROFILE=str(home),
                   APPDATA=str(home), LOCALAPPDATA=str(home))
        (home / "launch").mkdir()
        with patch.dict(os.environ, env, clear=True), chdir(home / "launch"):
            exe = daemon_path().parents[1] / "release/cdeskd.exe"
            with (
                patch("cdesk.__main__.daemon_path", return_value=exe),
                patch("cdesk.sessions.shutil.which", side_effect=which),
                patch("cdesk.persistent.launch_command", side_effect=command),
            ):
                asyncio.run(exercise(home))
        print("Daily workflow passed using synthetic identities only.")
