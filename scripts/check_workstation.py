"""Exercise the real F8 terminal path using two disposable Windows shells."""
import asyncio
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "clients/textual"))
from cdesk.__main__ import Picker
from cdesk.persistent import daemon_path
from cdesk.sessions import Profile
from cdesk.terminal_view import HIDDEN_GRACE_SECONDS
from cdesk.workstation import Workstation


async def wait_for(predicate, description):
    async with asyncio.timeout(25):
        while not predicate():
            await asyncio.sleep(.1)
    print(description, flush=True)


async def exercise(home):
    exe = daemon_path()
    if not exe.is_file():
        raise RuntimeError("Build cdesk-daemon and use the project virtual environment.")
    profile = Profile(home, None)
    created = []
    with patch("cdesk.__main__.active_profile", return_value=profile), \
            patch("cdesk.__main__.shortcuts", return_value={}):
        app = Picker()
        try:
            async with app.run_test(size=(132, 38)) as pilot:
                await pilot.press("f8")
                desk = app.screen
                if not isinstance(desk, Workstation):
                    raise RuntimeError("Workstation did not open")
                for name in ("alpha", "beta"):
                    await pilot.press("f2")
                    await wait_for(lambda: desk.current and desk.current not in created, f"Opened {name}")
                    created.append(desk.current)
                    pane = desk.views[desk.current]
                    await wait_for(lambda: pane.state == "running", "Connected")
                    await pilot.press(*"set", "space", *"CDESK_TEST", "equals_sign", *name, "enter")
                # The first hidden tab must reconnect without losing its shell.
                await asyncio.sleep(HIDDEN_GRACE_SECONDS + 1)
                await pilot.press("f6")
                if set(desk.pair) != set(created):
                    raise RuntimeError("Expected both terminals in split view")
                for host, name in zip(created, ("alpha", "beta")):
                    await pilot.resize_terminal(110 if name == "alpha" else 146, 32)
                    if desk.current != host:
                        await pilot.press("f7")
                    await pilot.press(*"echo", "space", "percent_sign", *"CDESK_TEST", "percent_sign", "enter")
                    pane = desk.views[host]
                    await wait_for(lambda: any(row.strip() == name for row in pane.vt.display),
                                   f"Verified isolated input in {name}")
                await pilot.press("f8")
                for host in created:
                    result = subprocess.check_output([exe, "status", host], timeout=6)
                    if result.strip() != b"running":
                        raise RuntimeError("Leaving the workstation stopped a shell")
                print("Both hosts survived leaving the workstation.")
                await pilot.press("f8")
                desk = app.screen
                for host in created.copy():
                    await desk.open_host(host)
                    pane = desk.views[host]
                    await wait_for(lambda: pane.state == "running", "Reopened running shell")
                    await pilot.press(*"exit", "enter")
                    await wait_for(lambda: pane.state.startswith("exit="), "Shell exit observed")
                    await pilot.press("f9")
                    subprocess.run([exe, "clear", host], timeout=8, check=True)
                    created.remove(host)
                print("Cleared both finished hosts.")
        finally:
            for host in created:
                subprocess.run([exe, "stop", host], timeout=8, check=True)
            # A stop reply precedes ConPTY teardown and release of its cwd.
            await asyncio.sleep(1)


if __name__ == "__main__":
    with TemporaryDirectory(prefix="cdesk-workstation-") as root:
        os.chdir(root)
        try:
            asyncio.run(exercise(Path(root)))
        finally:
            os.chdir(ROOT)
