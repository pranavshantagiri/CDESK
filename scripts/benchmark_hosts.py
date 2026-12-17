"""Windows host benchmark. Build with cargo build --release and use the project venv."""
import argparse
import asyncio
from contextlib import ExitStack, chdir
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from check_workstation import Picker, Profile, ROOT

EXE = ROOT / "target/release/cdeskd.exe"
SYSTEM = Path(os.environ["SystemRoot"]) / "System32"
CMD = SYSTEM / "cmd.exe"
PS = SYSTEM / "WindowsPowerShell/v1.0/powershell.exe"


def powershell(command):
    data = subprocess.check_output([PS, "-NoProfile", "-NonInteractive", "-Command", command],
                                   timeout=30)
    return json.loads(data)


def children(parents, name):
    ids = ",".join(str(int(pid)) for pid in parents)
    rows = powershell(f"$ids=@({ids}); ConvertTo-Json -Compress -InputObject "
                      f"@(Get-CimInstance Win32_Process -Filter \"Name='{name}'\" | "
                      "Where-Object { $_.ParentProcessId -in $ids } | "
                      "Select-Object -ExpandProperty ProcessId)")
    if len(rows) != len(parents):
        raise RuntimeError(f"Unexpected {name} child count for {ids}: {rows}")
    return rows


def sample(groups):
    ids = ",".join(str(int(pid)) for group in groups.values() for pid in group)
    # Hidden panes can release their bridges between samples. A vanished
    # bridge is optional, but every measured shell, host and UI must survive.
    rows = powershell(
        f"$ErrorActionPreference='Stop'; $required=Get-Process -Id {ids}; "
        f"$bridges=Get-CimInstance Win32_Process -Filter \"Name='cdeskd.exe' AND ParentProcessId={os.getpid()}\" | "
        "ForEach-Object { Get-Process -Id $_.ProcessId -ErrorAction SilentlyContinue }; "
        "@($required; $bridges) | Where-Object { $_ } | "
        "Select-Object Id,CPU,WorkingSet64 | ConvertTo-Json -Compress")
    by_id = {row["Id"]: row for row in rows}
    bridges = set(by_id).difference(*groups.values())
    return by_id, bridges


async def until(test):
    async with asyncio.timeout(20):
        while not test():
            await asyncio.sleep(.005)


def milliseconds(start):
    return round((perf_counter() - start) * 1000, 1)


async def run(home, count, seconds):
    # Direct shells wait on an open stdin pipe. No third-party terminal or model.
    with ExitStack() as stack:
        direct = []
        started = perf_counter()
        for _ in range(count):
            child = stack.enter_context(subprocess.Popen(
                [CMD, "/d", "/q"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW))
            stack.callback(child.kill)
            direct.append(child.pid)
            child.stdin.write(b"echo marker\r\n")
            child.stdin.flush()
            while True:
                line = child.stdout.readline()
                if not line:
                    raise RuntimeError("Standalone shell exited")
                if b"marker" in line:
                    break
        timings = {"direct_marker_ms": milliseconds(started)}
        started = perf_counter()
        hosts = []
        for _ in range(count):
            pid = int(subprocess.check_output([EXE, "start", CMD, "/d", "/q"], timeout=25))
            stack.callback(subprocess.run, [EXE, "stop", str(pid)], check=True, timeout=10)
            subprocess.run([EXE, "input", str(pid)], input=b"echo marker\r", check=True, timeout=8)
            async with asyncio.timeout(20):
                while b"marker" not in subprocess.check_output([EXE, "read", str(pid)], timeout=8):
                    await asyncio.sleep(.01)
            hosts.append(pid)
        timings["host_marker_ms"] = milliseconds(started)
        # Only the test hosts appear. No probing or listing other active terminals.
        stack.enter_context(patch("cdesk.__main__.active_profile", return_value=Profile(home, None)))
        stack.enter_context(patch("cdesk.__main__.daemon_path", return_value=EXE))
        stack.enter_context(patch("cdesk.workstation.hosts",
                                  return_value=[(str(pid), "running") for pid in hosts]))
        started = perf_counter()
        app = Picker()
        async with app.run_test(size=(132, 38)) as pilot:
            await pilot.press("f8")
            desk = app.screen
            for pid in hosts:
                await desk.open_host(str(pid))
                pane = desk.views[str(pid)]
                await until(lambda: "marker" in "".join(pane.vt.display))
            timings["ui_attach_ms"] = milliseconds(started)
            started = perf_counter()
            pane.enqueue(b"echo sent-token\r")
            await until(lambda: "sent-token" in "".join(pane.vt.display))
            timings["echo_ms"] = milliseconds(started)
            await desk.action_detach()
            started = perf_counter()
            await desk.open_host(str(hosts[-1]))
            pane = desk.views[str(hosts[-1])]
            await until(lambda: "sent-token" in "".join(pane.vt.display))
            timings["reconnect_ms"] = milliseconds(started)
            groups = {"direct": direct, "daemon": hosts, "hosted_cmd": children(hosts, "cmd.exe"),
                      "ui": [os.getpid()]}
            before, initial = await asyncio.to_thread(sample, groups)
            idle = perf_counter()
            await asyncio.sleep(seconds)
            after, final = await asyncio.to_thread(sample, groups)
            timings["sample_interval_ms"] = milliseconds(idle)
        print(count, timings, flush=True)
        for label, pids in groups.items():
            cpu = sum(after[p]["CPU"] - before[p]["CPU"] for p in pids)
            ws = [sum(s[p]["WorkingSet64"] for p in pids) / 2**20 for s in (before, after)]
            print(f"{label}: {cpu:.3f} CPU seconds, {ws[0]:.2f} -> {ws[1]:.2f} MiB", flush=True)
        # CPU deltas are defined only for bridges present at both endpoints.
        cpu = sum(after[p]["CPU"] - before[p]["CPU"] for p in initial & final)
        start_ws = sum(before[p]["WorkingSet64"] for p in initial) / 2**20
        end_ws = sum(after[p]["WorkingSet64"] for p in final) / 2**20
        print(f"bridges ({len(initial)} -> {len(final)}): {cpu:.3f} surviving CPU seconds, "
              f"{start_ws:.2f} -> {end_ws:.2f} MiB", flush=True)
    await asyncio.sleep(1)


async def main(seconds):
    for count in (1, 4):
        with TemporaryDirectory(prefix="cdesk-bench-") as tmp, chdir(tmp), patch.dict(
                os.environ, USERPROFILE=tmp, CLAUDE_CONFIG_DIR=tmp):
            await run(Path(tmp), count, seconds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=int, default=60)
    args = parser.parse_args()
    if args.seconds < 1:
        parser.error("Expected a positive duration")
    asyncio.run(main(args.seconds))
