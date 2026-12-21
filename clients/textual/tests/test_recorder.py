from concurrent.futures import ThreadPoolExecutor
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from cdesk import recorder as rec


class RecorderTest(TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch("cdesk.recorder.Path.home", return_value=self.home))

    def hook(self, sid, payload):
        with patch.dict(os.environ, CDESK_RECORDING=sid), patch.object(sys, "stdin") as stream:
            stream.buffer = io.BytesIO(json.dumps(payload).encode())
            return rec.hook()

    def test_disabled_read_and_hook_do_not_create_storage(self):
        self.assertEqual(rec.sessions(), [])
        self.assertEqual(self.hook("", {}), 0)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_bounds_order_and_export(self):
        with patch.object(rec, "MAX_ACTIVITY", 4), patch.object(rec, "MAX_SESSIONS", 2):
            old, sid, other = (rec.create("shell") for _ in range(3))
            self.assertEqual(rec.sessions(), [other, sid])
            with self.assertRaises(ValueError):
                rec.read(old)
            rec.emit(sid, "git", head="abc123f", dirty=False, changed=0)
            rec.emit(sid, "launch", pid=55)
            for n in range(4):
                rec.emit(sid, "resource", cpu_ms=n, rss_bytes=100)
            rec.emit(sid, "exit", code=0, duration_ms=205)
            events = rec.read(sid)
            self.assertEqual([e["kind"] for e in events], ["start", "git", "launch", "resource", "exit"])
            self.assertEqual(events[-2]["fields"]["cpu_ms"], 3)
            summary = rec.summaries()[1]
            self.assertEqual(summary["dropped"], 3)
            self.assertTrue(summary["finished"])
            path = rec.export(sid)
            self.assertNotEqual(path, rec.export(sid))
            rec.delete(sid)
            self.assertEqual(rec.sessions(), [other])
            self.assertEqual(json.loads(path.read_text())["events"], events)
            with self.assertRaises(ValueError):
                rec.export("../outside")

    def test_reject_untrusted_hook_fields_and_after_exit(self):
        sid = rec.create("claude")
        for payload in [{"kind":"exit","fields":{"code":0}},
                        {"kind":"usage","fields":{"cost_usd":float("nan")}},
                        {"kind":"usage","fields":{"input_tokens":True}},
                        {"kind":"tool","fields":{"tool":"command","args":"SECRET"}},
                        {"kind":"tool","fields":{"tool":"SECRET"}},
                        {"hook_event_name":"PreToolUse","extra":"x" * rec.MAX_INPUT}]:
            self.assertEqual(self.hook(sid, payload), 1)
        self.assertEqual(len(rec.read(sid)), 1)
        usage = {"kind":"usage","fields":{"input_tokens":1,"cost_usd":0.01,"context_limit":2048}}
        self.assertEqual(self.hook(sid, usage), 0)
        rec.emit(sid, "exit", code=0)
        self.assertEqual(self.hook(sid, usage), 1)
        self.assertEqual(rec.read(sid)[1]["fields"], usage["fields"])

    def test_isolated_claude_hook(self):
        sid = rec.create("claude")
        env = dict(os.environ, USERPROFILE=str(self.home), HOME=str(self.home), CDESK_RECORDING=sid)
        result = subprocess.run([sys.executable, "-I", rec.__file__, "hook"], env=env,
                                input=b'{"hook_event_name":"PostToolUseFailure","tool_name":"Bash",'
                                      b'"tool_input":{"command":"SECRET"}}',
                                timeout=15, capture_output=True, check=True)
        self.assertEqual(result.stdout + result.stderr, b"")
        self.assertEqual(rec.read(sid)[1]["fields"], {"tool":"command","status":"failed"})
        self.assertNotIn(b"SECRET", rec._path().read_bytes())

    def test_multi_writer(self):
        sid = rec.create("other")
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(lambda i: rec.emit(sid, "usage", input_tokens=i), range(9)))
        self.assertEqual(sorted(e["fields"]["input_tokens"] for e in rec.read(sid)[1:]), list(range(9)))

    def test_status_line_does_not_turn_window_counts_into_session_usage(self):
        sid = rec.create("claude")
        payload = {"cwd": "private", "cost": {"total_cost_usd": 0.12},
                   "context_window": {"total_input_tokens": 12, "total_output_tokens": 9,
                                      "context_window_size": 4000, "other": "private"}}
        self.assertEqual(self.hook(sid, payload), 0)
        self.assertEqual(rec.read(sid)[1]["fields"], {
            "estimated_cost_usd": 0.12, "context_used": 12, "context_output": 9, "context_limit": 4000})
        self.assertNotIn(b"private", rec._path().read_bytes())
