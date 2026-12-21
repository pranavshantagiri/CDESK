import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from cdesk import record_run, recorder


class RunTests(TestCase):
    def setUp(self):
        home = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, USERPROFILE=str(home), HOME=str(home)))
        self.home = home

    def test_foreground_failure_has_no_arguments_or_output(self):
        command = [sys.executable, "-I", "-c", "import sys; sys.exit(3)", "private-prompt"]
        before = os.environ.get("CDESK_RECORDING")
        with (patch("cdesk.record_run.model_command", return_value=(command, {})),
              patch("cdesk.record_run.measure.snapshot", return_value={}) as snapshot):
            self.assertEqual(record_run.run_recorded("codex:private-model", None), 3)
        self.assertEqual(os.environ.get("CDESK_RECORDING"), before)
        self.assertEqual(snapshot.call_count, 2)
        sid, = recorder.sessions()
        events = recorder.read(sid)
        self.assertEqual(events[-1]["kind"], "exit")
        self.assertEqual(events[-1]["fields"]["code"], 3)
        raw = recorder.export(sid).read_text(encoding="utf8")
        self.assertNotIn("private-prompt", raw)
        self.assertNotIn("private-model", raw)
        self.assertNotIn(str(self.home), raw)

    def test_launch_failure_marked(self):
        with (patch("cdesk.record_run.model_command", return_value=([str(self.home / "absent")], {})),
              patch("cdesk.record_run.measure.snapshot", return_value={}),
              self.assertRaises(OSError)):
            record_run.run_recorded("opencode", None)
        sid, = recorder.sessions()
        self.assertEqual(recorder.read(sid)[-1]["fields"]["stage"], "launch")

    def test_write_failure_does_not_kill_client(self):
        command = [sys.executable, "-I", "-c", "pass"]
        with (patch("cdesk.record_run.model_command", return_value=(command, {})),
              patch("cdesk.record_run.measure.snapshot", return_value={}),
              patch("cdesk.recorder.emit", side_effect=sqlite3.OperationalError),
              patch("cdesk.recorder.create", return_value="demo")):
            self.assertEqual(record_run.run_recorded("codex", None), 0)

    def test_claude_hook_command_in_isolated_process(self):
        sid = recorder.create("claude")
        settings = json.loads(record_run.claude_settings())["hooks"]
        self.assertEqual(set(settings), {"PostToolUse", "PostToolUseFailure"})
        for event in settings:
            handler = settings[event][0]["hooks"][0]
            packet = {"hook_event_name": event, "tool_name": "Edit",
                      "tool_input": {"file_path": "sensitive-name"}}
            subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive",
                            "-Command", handler["command"]], input=json.dumps(packet).encode(),
                           env=dict(os.environ, CDESK_RECORDING=sid), cwd=self.home,
                           timeout=15, check=True)
        rows = [e for e in recorder.read(sid) if e["kind"] == "tool"]
        self.assertEqual([e["fields"]["status"] for e in rows], ["ok", "failed"])
        self.assertNotIn("sensitive-name", str(rows))
