"""Reconstruct one offline Windows shell session in a temporary repository."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "clients/textual"))
from cdesk import recorder
from cdesk.record_run import run_recorded


def verify(home):
    workspace = home / "demo project"
    workspace.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(USERPROFILE=str(home), HOME=str(home), GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull, TEST_PYTHON=sys.executable,
               TEST_HOOK=recorder.__file__)
    for args in (["init", "-q"], ["-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                                "commit", "--allow-empty", "-qm", "root"]):
        subprocess.run(["git", *args], cwd=workspace, env=env, timeout=10, check=True)
    commands = [
        "@echo off",
        "echo sensitive-output>private-file.txt",
        'echo {"kind":"tool","fields":{"tool":"edit","status":"ok"}}|"%TEST_PYTHON%" -I "%TEST_HOOK%" hook',
        'echo {"kind":"tool","fields":{"tool":"test","status":"failed"}}|"%TEST_PYTHON%" -I "%TEST_HOOK%" hook',
        'echo {"kind":"usage","fields":{"input_tokens":50,"output_tokens":2,"context_used":52,'
        '"context_limit":1024,"cost_usd":0.01}}|"%TEST_PYTHON%" -I "%TEST_HOOK%" hook',
        "exit 7",
    ]
    result = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()), "--fixture"],
                            cwd=workspace, env=env, input="\r\n".join(commands) + "\r\n",
                            text=True, capture_output=True, timeout=45)
    assert result.returncode == 7, result.returncode
    with patch("cdesk.recorder.Path.home", return_value=home):
        sid, = recorder.sessions()
        path = recorder.export(sid)
        raw = path.read_bytes()
        report = json.loads(raw)
        events = report["events"]
        assert events == recorder.read(sid)
        assert events[0]["fields"] == {"client": "shell"}
        assert events[-1]["fields"]["code"] == 7
        assert [e["fields"]["changed"] for e in events if e["kind"] == "git"] == [0, 1]
        assert [e["fields"]["status"] for e in events if e["kind"] == "tool"] == ["ok", "failed"]
        assert any(e["kind"] == "resource" for e in events)
        assert any(e["kind"] == "usage" and e["fields"]["context_used"] == 52 for e in events)
        for marker in (b"sensitive-output", b"private-file.txt", b"TEST_PYTHON"):
            assert marker not in raw and marker not in recorder._path().read_bytes()
        print(f"Verified {len(events)} events. Clean to dirty, edit, failed test, usage and exit 7.")
        recorder.delete(sid)
        assert not recorder.sessions() and path.exists()


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixture"]:
        sys.exit(run_recorded("shell", None))
    with TemporaryDirectory() as tmp:
        verify(Path(tmp).resolve())
