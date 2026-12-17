"""Windows terminal soak check. Uses only temporary cmd.exe hosts created here."""
import argparse
import asyncio
import os
from pathlib import Path
import subprocess
from time import monotonic

from cdesk.terminal_view import Bridge, frame


EXE = Path(__file__).resolve().parents[1] / "target/release/cdeskd.exe"


async def exercise(host, number, seconds):
    deadline = monotonic() + seconds
    offset = cycles = gaps = 0
    while monotonic() < deadline:
        async with Bridge(EXE, host) as bridge:
            await bridge.request(f"resize {24 + cycles % 8} {90 + cycles % 16}".encode())
            marker = f"CDESK-{number}-{cycles}-DONE".encode()
            await bridge.request(b"input for /L %i in (1,1,150) do @echo " +
                                 b"x" * 64 + b"\r")
            await bridge.request(b"input echo " + marker + b"\r")
            tail = b""
            async with asyncio.timeout(12):
                while marker not in tail:
                    start, end, state, body = frame(await bridge.request(f"read {offset}".encode()))
                    if state != "running" or end < offset:
                        raise RuntimeError("Unexpected exit or offset regression")
                    gaps += int(start > offset)
                    offset = end
                    tail = tail[-64:] + body
                    if any(f"CDESK-{other}-".encode() in tail for other in range(4) if other != number):
                        raise RuntimeError("Cross-host output detected")
                    if not body:
                        await asyncio.sleep(.04)
            cycles += 1
        await asyncio.sleep(.2)
    print(f"Shell {number} completed {cycles} cycles, {offset} bytes, {gaps} gaps")
    if gaps:
        raise RuntimeError("Viewer missed output")


async def run(seconds):
    hosts = []
    try:
        for _ in range(4):
            shell = Path(os.environ["SystemRoot"]) / "System32/cmd.exe"
            host = subprocess.check_output([EXE, "start", shell, "/d", "/q"], timeout=25).strip()
            hosts.append(str(int(host)))
        async with asyncio.TaskGroup() as group:
            for number, host in enumerate(hosts):
                group.create_task(exercise(host, number, seconds))
    finally:
        for host in hosts:
            subprocess.run([EXE, "stop", host], timeout=10, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=int, default=60)
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error("Expected a positive duration")
    asyncio.run(run(args.seconds))
