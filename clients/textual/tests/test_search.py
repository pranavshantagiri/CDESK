import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch
from uuid import uuid4

from textual.widgets import Input

from cdesk.__main__ import Picker
from cdesk.search import Messages, search
from cdesk.sessions import Profile


class SearchTest(IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.root = self.home / "projects"
        self.path = self.root / "example" / f"{uuid4()}.jsonl"
        self.path.parent.mkdir(parents=True)
        base = {"sessionId": self.path.stem, "cwd": str(self.home)}
        rows = [
            dict(base, type="user", message={"content": "hello"}),
            dict(base, type="assistant", message={"content": [
                {"type": "thinking", "thinking": "omit"},
                {"type": "text", "text": "later\n[Literal] answer"},
            ]}),
            dict(base, type="user", message={"content": [{"type": "tool_result", "content": "omit"}]}),
            dict(base, type="user", isSidechain=True, message={"content": "omit"}),
            dict(base, type="user", sessionId="other", message={"content": "omit"}),
        ]
        self.path.write_text("\n".join(map(json.dumps, rows)) + "\n{")

    def test_search_read_only(self):
        before = self.path.read_bytes()
        session, excerpt = search(self.root, "LATER [literal]")[0]
        self.assertEqual(session.id, self.path.stem)
        self.assertIn("[Literal]", excerpt)
        self.assertFalse(search(self.root, "omit"))
        self.assertFalse(search(self.root, "hello", lambda: True))
        self.assertFalse(search(self.home / "other", "hello"))
        self.assertEqual(self.path.read_bytes(), before)

    async def test_search_and_resume(self):
        with patch("cdesk.__main__.active_profile", return_value=Profile(self.home, None)):
            app = Picker()
            async with app.run_test() as pilot:
                await pilot.press("l", "f6", "a", "t", "e", "r", "enter")
                await app.workers.wait_for_complete()
                self.assertIsInstance(app.screen, Messages)
                self.assertEqual(len(app.screen.hits), 1)
                await pilot.press("escape")
                self.assertEqual(app.query_one(Input).value, "l")
                await pilot.press("f6", "enter")
                await app.workers.wait_for_complete()
                await pilot.press("enter")
            self.assertEqual(app.return_value.id, self.path.stem)
