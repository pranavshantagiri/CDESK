import json
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.screen import ModalScreen
from textual.widgets import Input, OptionList, Static

from cdesk.__main__ import Picker
from cdesk.sessions import Profile
from cdesk.studio import (activity, budget_banner, budget_events, channel, department_host, header, order,
                          receipts, studio_path, usage_summary, worker_budget, worker_usd, workers)
from cdesk.studio_screen import Studio


def worker(wid, state="running", age=5, **extra):
    now = time.time()
    return {"id": wid, "kind": "subagent", "type": "builder", "dept": None, "project": "demo",
            "task": f"task {wid}", "prompt": "line\n" * 30, "state": state,
            "started": now - age - 10, "last_ts": now - age, "last_action": "Bash npm test",
            "calls": 3, **extra}


class StudioTest(IsolatedAsyncioTestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.studio = Path(directory.name) / "studio"
        self.runtime = self.studio / ".runtime"
        (self.runtime / "workers").mkdir(parents=True)
        self.project = self.studio / "projects" / "demo" / ".studio"
        self.project.mkdir(parents=True)
        self.enterContext(patch("cdesk.__main__.shortcuts", return_value={}))
        self.enterContext(patch("cdesk.__main__.active_profile", return_value=Profile(self.studio, None)))

    def put(self, data):
        (self.runtime / "workers" / f"{data['id']}.json").write_text(json.dumps(data), encoding="utf-8")

    def orders(self):
        path = self.runtime / "control.jsonl"
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def test_workers_skip_stale_and_sort_running_first(self):
        self.put(worker("old", age=25 * 3600))
        self.put(worker("finished", state="done", age=1))
        self.put(worker("held", state="paused"))
        self.put(worker("live"))
        (self.runtime / "workers" / "broken.json").write_text("{", encoding="utf-8")
        self.assertEqual([w["id"] for w in workers(self.studio)], ["live", "held", "finished"])

    def test_activity_tail_and_channel(self):
        path = self.runtime / "workers" / "live.jsonl"
        path.write_text("".join(json.dumps({"ts": i, "event": "tool", "text": str(i)}) + "\n"
                                for i in range(30)) + "not json\n", encoding="utf-8")
        events = activity(self.studio, "live", 5)
        self.assertEqual([e["text"] for e in events], ["26", "27", "28", "29"])
        self.assertEqual(activity(self.studio, "missing"), [])
        (self.project / "channel.jsonl").write_text("".join(
            json.dumps({"ts": i, "from": "a", "to": "b", "msg": f"m{i}"}) + "\n" for i in range(8)))
        self.assertEqual([c["msg"] for c in channel(self.studio, "demo")], [f"m{i}" for i in range(3, 8)])
        self.assertEqual(channel(self.studio, "../demo"), [])

    def test_orders_append_and_validate(self):
        for target, action in [("live", "pause"), ("live", "resume"), ("dept:gameplay", "stop"), ("all", "pause")]:
            order(self.studio, target, action)
        order(self.studio, "live", "redirect", "  Use WASD  ")
        lines = self.orders()
        self.assertEqual([(o["target"], o["action"]) for o in lines],
                         [("live", "pause"), ("live", "resume"), ("dept:gameplay", "stop"),
                          ("all", "pause"), ("live", "redirect")])
        self.assertEqual(lines[-1]["message"], "Use WASD")
        for entry in lines:
            self.assertEqual(entry["by"], "cdesk")
            self.assertRegex(entry["seq"], r"^[0-9a-f]{12}$")
            self.assertIsInstance(entry["ts"], float)
        for target, action, message in [("live", "redirect", " "), ("bad target", "pause", ""),
                                         ("", "pause", ""), ("live", "kill", ""), ("dept:Bad", "stop", "")]:
            with self.assertRaises(ValueError):
                order(self.studio, target, action, message)
        self.assertEqual(len(self.orders()), 5)

    def test_department_host_lookup(self):
        (self.project / "departments.json").write_text(json.dumps({
            "gameplay": {"host": "42", "model": "opus", "state": "running"},
            "art": {"host": "not-a-host"}}))
        dept = worker("dept-gameplay", kind="department", dept="gameplay")
        self.assertEqual(department_host(self.studio, dept), "42")
        self.assertEqual(department_host(self.studio, dict(dept, project=None)), "42")
        self.assertIsNone(department_host(self.studio, dict(dept, id="dept-art", dept="art")))
        self.assertIsNone(department_host(self.studio, worker("sub")))

    def test_studio_path_from_config(self):
        home = self.studio.parent
        with patch("cdesk.studio.Path.home", return_value=home):
            self.assertEqual(studio_path(), home / "Desktop" / "agent-studio")
            (home / ".cdesk").mkdir()
            (home / ".cdesk" / "studio.toml").write_text(f"path = '{self.studio}'\n")
            self.assertEqual(studio_path(), self.studio)

    async def test_missing_studio(self):
        app = Picker()
        with (patch("cdesk.__main__.recent", return_value=[]),
              patch("cdesk.studio_screen.studio_path", return_value=self.studio / "nowhere")):
            async with app.run_test() as pilot:
                await pilot.press("f9")
                self.assertIsInstance(app.screen, Studio)
                text = str(app.screen.query_one("#detail", Static).render())
                self.assertIn("Agent Studio not found", text)
                await pilot.press("p", "P", "escape")
                self.assertNotIsInstance(app.screen, ModalScreen)
        self.assertFalse((self.runtime / "control.jsonl").exists())

    async def test_screen_orders_and_keeps_highlight(self):
        self.put(worker("alpha"))
        self.put(worker("beta", age=1))
        self.put(worker("dept-gameplay", kind="department", dept="gameplay", state="paused"))
        (self.project / "departments.json").write_text(json.dumps({"gameplay": {"host": "42"}}))
        (self.project / "channel.jsonl").write_text(json.dumps({"ts": 1, "from": "director",
                                                                "to": "gameplay", "msg": "hello"}) + "\n")
        app = Picker()
        with (patch("cdesk.__main__.recent", return_value=[]),
              patch("cdesk.studio_screen.studio_path", return_value=self.studio)):
            async with app.run_test(size=(140, 40)) as pilot:
                await pilot.press("ctrl+p", "escape", "f9")
                screen = app.screen
                self.assertIsInstance(screen, Studio)
                self.assertEqual([w["id"] for w in screen.rows], ["beta", "alpha", "dept-gameplay"])
                self.assertIn("task beta", str(screen.query_one(OptionList).get_option_at_index(0).prompt))
                self.assertIn("hello", str(screen.query_one("#channel", Static).render()))
                await pilot.press("p")
                self.assertEqual([(o["target"], o["action"]) for o in self.orders()], [("beta", "pause")])
                await pilot.press("down")
                self.put(worker("gamma", age=0))
                screen.tick()
                self.assertEqual(screen.current()["id"], "alpha")
                await pilot.press("s", "n", "s", "y", "R")
                await pilot.press("e")
                self.assertTrue(screen.editing)
                self.put(worker("delta", age=0))
                screen.tick()
                self.assertNotIn("delta", [w["id"] for w in screen.rows])
                await pilot.press("enter")  # empty redirect is refused
                self.assertTrue(screen.editing)
                await pilot.press("o", "k", "enter")
                self.assertFalse(screen.editing)
                await pilot.press("e", "x", "escape")
                self.assertFalse(screen.editing)
                self.assertIsInstance(app.screen, Studio)
                self.assertEqual([(o["target"], o["action"], o["message"]) for o in self.orders()[1:]],
                                 [("alpha", "stop", ""), ("all", "resume", ""), ("alpha", "redirect", "ok")])

                class Desk(ModalScreen):
                    def __init__(self, exe, profile, host):
                        super().__init__()
                        self.host = host

                with (patch.dict("sys.modules", {"cdesk.workstation": SimpleNamespace(Workstation=Desk)}),
                      patch("cdesk.studio_screen.daemon_path", return_value=Path(__file__))):
                    screen.query_one(OptionList).highlighted = len(screen.rows) - 1
                    await pilot.press("enter")
                    self.assertIsInstance(app.screen, Desk)
                    self.assertEqual(app.screen.host, "42")
                    app.pop_screen()
                with patch("cdesk.studio_screen.daemon_path", return_value=self.studio / "missing.exe"):
                    await pilot.press("enter")
                    self.assertIs(app.screen, screen)
                await pilot.press("escape")
                self.assertNotIsInstance(app.screen, ModalScreen)


    def put_json(self, rel, data):
        path = self.runtime / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")

    def put_budget(self, *events):
        self.put_json("budget.jsonl", "".join(json.dumps(e) + "\n" for e in events) + "bad line\n")

    def test_spend_helpers_and_missing_files(self):
        self.assertEqual(usage_summary(self.studio), {})
        self.assertEqual(header([], {}), "")
        self.assertIsNone(worker_usd(self.studio, worker("a")))
        self.put_json("usage/b.json", {"usd": 0.5})
        self.assertEqual(worker_usd(self.studio, worker("b")), 0.5)
        self.put_json("usage-summary.json", {"total_usd": 1.234, "by_worker": {"a": 0.25}})
        summary = usage_summary(self.studio)
        self.assertEqual(worker_usd(self.studio, worker("a"), summary), 0.25)
        self.put_json("usage-summary.json", "[1]")
        self.assertEqual(usage_summary(self.studio), {})
        rows = [worker("a"), worker("b"), worker("c", state="redirected"), worker("d", state="redirected")]
        self.assertEqual(header(rows, summary),
                         "≈ $1.23 API-equivalent   ·   2 running   ·   2 redirected   ·   "
                         "↻ 2 waiting for new instructions")

    def test_budget_events_banner_and_worker_line(self):
        now = time.time()
        self.assertEqual(budget_events(self.studio), [])
        self.put_budget(
            {"ts": now - 7200, "scope": "worker", "target": "old", "usd": 3.1, "limit": 3, "level": "limit"},
            {"ts": now - 60, "scope": "worker", "target": "warn", "usd": 2.5, "limit": 3, "level": "warn"},
            {"ts": now - 30, "scope": "project", "target": "project:demo", "usd": 15.2, "limit": 15,
             "level": "limit"})
        events = budget_events(self.studio)
        self.assertEqual(len(events), 3)
        self.assertEqual(budget_banner(events, now),
                         "Paused by budget: project:demo ($15.20 / $15.00) — press r on it or R to resume")
        self.assertEqual(budget_banner(events[:2], now), "")
        self.assertEqual(worker_budget(worker("x"), events)["level"], "limit")
        self.assertEqual(worker_budget(worker("warn", project="other"), events)["level"], "warn")
        self.assertIsNone(worker_budget(worker("z", project="other"), events))

    def test_receipts_from_worker_file_or_activity(self):
        w = worker("r", receipts=[{"ts": 1, "cmd": "pytest", "exit": 0, "out": "ok"}])
        self.assertEqual(receipts(self.studio, w)[0]["cmd"], "pytest")
        (self.runtime / "workers" / "e.jsonl").write_text("".join(json.dumps(e) + "\n" for e in [
            {"ts": 1, "event": "tool", "text": "Bash x"},
            {"ts": 2, "event": "result", "text": "npm test", "exit": 1, "out": "a\nFAILED"}]))
        found = receipts(self.studio, worker("e"))
        self.assertEqual([(r["cmd"], r["exit"]) for r in found], [("npm test", 1)])
        self.assertEqual(receipts(self.studio, worker("none")), [])

    async def test_screen_shows_spend_receipts_budget_and_banner(self):
        now = time.time()
        self.put(worker("alpha", receipts=[
            {"ts": now, "cmd": "pytest -q", "exit": 0, "out": "5 passed"},
            {"ts": now, "cmd": "npm build", "exit": 2, "out": "x\nBuild failed\n"},
            {"ts": now, "cmd": "ls", "exit": None, "out": ""}]))
        self.put(worker("held", state="redirected", age=1))
        self.put_json("usage-summary.json", {"total_usd": 2.5, "by_worker": {"alpha": 1.75}})
        self.put_budget({"ts": now - 10, "scope": "worker", "target": "alpha", "usd": 3.2, "limit": 3,
                         "level": "limit"})
        app = Picker()
        with (patch("cdesk.__main__.recent", return_value=[]),
              patch("cdesk.studio_screen.studio_path", return_value=self.studio)):
            async with app.run_test(size=(140, 50)) as pilot:
                await pilot.press("f9")
                screen = app.screen
                summary = screen.query_one("#summary", Static)
                self.assertTrue(summary.display)
                text = str(summary.render())
                for part in ("≈ $2.50 API-equivalent", "1 running", "1 redirected", "↻ 1 waiting"):
                    self.assertIn(part, text)
                banner = screen.query_one("#banner", Static)
                self.assertTrue(banner.display)
                self.assertIn("Paused by budget: alpha ($3.20 / $3.00)", str(banner.render()))
                ids = [w["id"] for w in screen.rows]
                row = str(screen.query_one(OptionList).get_option_at_index(ids.index("alpha")).prompt)
                self.assertIn("≈ $1.75", row)
                screen.query_one(OptionList).highlighted = ids.index("alpha")
                await pilot.pause()
                detail = str(screen.query_one("#detail", Static).render())
                for part in ("Receipts", "✓ pytest -q", "5 passed", "✗ npm build", "Build failed",
                             "? ls", "limit: $3.20 / $3.00"):
                    self.assertIn(part, detail)
                await pilot.press("r")  # resume a budget-paused worker appends a resume order
                self.assertEqual([(o["target"], o["action"]) for o in self.orders()], [("alpha", "resume")])

    async def test_screen_without_v2_files_has_no_banner(self):
        self.put(worker("alpha"))
        app = Picker()
        with (patch("cdesk.__main__.recent", return_value=[]),
              patch("cdesk.studio_screen.studio_path", return_value=self.studio)):
            async with app.run_test(size=(140, 40)) as pilot:
                await pilot.press("f9")
                self.assertFalse(app.screen.query_one("#banner", Static).display)
                self.assertIn("1 running", str(app.screen.query_one("#summary", Static).render()))
                self.assertNotIn("API-equivalent", str(app.screen.query_one("#summary", Static).render()))
