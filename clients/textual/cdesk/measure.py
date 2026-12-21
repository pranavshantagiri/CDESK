"""Optional Flight Recorder samples. Neither operation starts a background service."""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import re
import shutil
import subprocess
from threading import Timer


_STATUS_LIMIT = 1024 * 1024


def snapshot(cwd: Path) -> dict:
    """Count changed paths in one Git status, including individual untracked files."""
    exe = shutil.which("git.exe" if os.name == "nt" else "git")
    if not exe:
        return {}
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    command = [exe, "--no-pager", "--no-optional-locks", "-c", "core.fsmonitor=false",
               "status", "--porcelain=v2", "--branch", "--no-ahead-behind", "-z",
               "--no-renames", "--untracked-files=all", "--ignore-submodules=all"]
    try:
        with subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as child:
            timer = Timer(5, child.kill)
            timer.start()
            try:
                data = child.stdout.read(_STATUS_LIMIT + 1)
                if len(data) > _STATUS_LIMIT:
                    child.kill()
                    return {}
                if child.wait():
                    return {}
            finally:
                timer.cancel()
    except (OSError, ValueError, subprocess.SubprocessError):
        return {}
    # Reject incomplete output instead of reporting a partial count as exact.
    if not data.endswith(b"\0"):
        return {}
    head = None
    count = 0
    for entry in data.split(b"\0"):
        if entry.startswith(b"# branch.oid "):
            head = entry[len(b"# branch.oid "):]
        elif entry.startswith((b"1 ", b"u ", b"? ")):
            count += 1
        elif entry and not entry.startswith(b"# "):
            return {}
    if not head or not re.fullmatch(rb"[a-f0-9]{40}(?:[a-f0-9]{24})?", head):
        return {}
    return {"head": head.decode("ascii"), "dirty": bool(count), "changed": count}


if os.name == "nt":
    class _Counters(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD), ("faults", wintypes.DWORD),
            ("peak", ctypes.c_size_t), ("working_set", ctypes.c_size_t),
            ("remaining", ctypes.c_size_t * 6),
        ]

    _kernel = ctypes.WinDLL("kernel32")
    _open = _kernel.OpenProcess
    _open.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _open.restype = wintypes.HANDLE
    _close = _kernel.CloseHandle
    _close.argtypes = [wintypes.HANDLE]
    _times = _kernel.GetProcessTimes
    _times.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(ctypes.c_uint64)] * 4
    _memory = _kernel.K32GetProcessMemoryInfo
    _memory.argtypes = [wintypes.HANDLE, ctypes.POINTER(_Counters), wintypes.DWORD]


def resources(pid: int) -> dict:
    """Cumulative CPU time and current working set for this PID alone."""
    if os.name != "nt" or type(pid) is not int or not 0 < pid <= 0xffffffff:
        return {}
    handle = _open(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return {}
    try:
        created, exited, kernel, user = (ctypes.c_uint64() for _ in range(4))
        memory = _Counters(cb=ctypes.sizeof(_Counters))
        if not _times(handle, created, exited, kernel, user) or exited.value:
            return {}
        if not _memory(handle, memory, memory.cb):
            return {}
        return {"cpu_ms": (kernel.value + user.value) // 10000,
                "rss_bytes": memory.working_set}
    finally:
        _close(handle)
