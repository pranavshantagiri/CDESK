import asyncio
from pathlib import Path
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from textual.app import App
from textual.events import Key, Paste

from cdesk.terminal_view import TerminalView, frame, key_bytes


class MockBridge:
    def __init__(self):
        self.requests = []
        self.output = b"\x1b[105m[bold]hello\x1b[0m\x1b]0;ignored\x07"
        self.closed = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        self.closed = True

    async def request(self, body):
        self.requests.append(body)
        if body.startswith(b"read "):
            offset = int(body.split()[1])
            return f"{offset} {len(self.output)} running\n".encode() + self.output[offset:]
        return b""


class Fixture(App):
    def on_terminal_view_state_changed(self, event):
        self.last_state = event.state

    def compose(self):
        yield TerminalView(Path("cdeskd.exe"), "123")


class TerminalViewTest(IsolatedAsyncioTestCase):
    def test_stream_and_malformed_offsets(self):
        view = TerminalView(Path("cdeskd.exe"), "42")
        view.consume(b"0 3 running\nA\xe2\x82")
        view.consume(b"3 4 running\n\xac")
        self.assertTrue(view.vt.display[0].startswith("A€"))
        view.consume(b"100 102 exit=0\nOK")
        self.assertTrue(view.vt.display[0].startswith("OK"))
        self.assertEqual(view.state, "exit=0")
        for body in (b"0 4 running\nhi", b"4 2 running\n", b"0 0 running", b"0 0 bogus\n"):
            with self.assertRaises(ValueError):
                frame(body)

    def test_keys(self):
        self.assertEqual(key_bytes(Key("up", None)), b"\x1b[A")
        self.assertEqual(key_bytes(Key("up", None), application=True), b"\x1bOA")
        self.assertEqual(key_bytes(Key("ctrl+c", None)), b"\x03")
        self.assertEqual(key_bytes(Key("enter", None)), b"\r")
        self.assertEqual(key_bytes(Key("e", "é")), b"\xc3\xa9")

    async def test_closed_bridge_is_reported_and_reaped(self):
        class ClosedBridge(MockBridge):
            async def request(self, body):
                raise asyncio.IncompleteReadError(b"", 4)

        app = Fixture()
        bridge = ClosedBridge()
        with patch("cdesk.terminal_view.Bridge", return_value=bridge):
            async with app.run_test():
                for _ in range(25):
                    if getattr(app, "last_state", None):
                        break
                    await asyncio.sleep(.05)
                self.assertEqual(app.last_state, "disconnected")
                self.assertTrue(bridge.closed)

    async def test_visible_terminal_and_paste(self):
        bridge = MockBridge()
        app = Fixture()
        with patch("cdesk.terminal_view.Bridge", return_value=bridge):
            async with app.run_test(size=(72, 15)) as pilot:
                view = app.query_one(TerminalView)
                view.focus()
                for _ in range(20):
                    if view.state == "running":
                        break
                    await asyncio.sleep(.05)
                self.assertEqual(view.state, "running")
                self.assertIn(b"resize 15 72", bridge.requests)
                self.assertIn("[bold]hello", view.render().plain)
                self.assertNotIn("ignored", view.render().plain)
                self.assertNotIn("\x1b", view.render().plain)
                await pilot.press("x", "enter")
                view.post_message(Paste("y" * 5000))
                for _ in range(20):
                    typed = [item[6:] for item in bridge.requests if item.startswith(b"input ")]
                    if len(b"".join(typed)) == 5002:
                        break
                    await asyncio.sleep(.05)
                self.assertEqual(b"".join(typed), b"x\r" + b"y" * 5000)
                self.assertLessEqual(max(map(len, typed)), 4000)
                view.display = False
                await pilot.pause()
                count = len(bridge.requests)
                await asyncio.sleep(.55)
                self.assertEqual(len(bridge.requests), count)
            self.assertTrue(bridge.closed)

    async def test_tab_suspends_bridge_and_resumes_at_retained_offset(self):
        first, second = MockBridge(), MockBridge()
        second.output += b" more"
        with patch("cdesk.terminal_view.Bridge", side_effect=[first, second]), patch(
                "cdesk.terminal_view.HIDDEN_GRACE_SECONDS", .05):
            app = Fixture()
            async with app.run_test() as pilot:
                view = app.query_one(TerminalView)
                async with asyncio.timeout(5):
                    while view.state != "running":
                        await asyncio.sleep(.03)
                view.display = False
                async with asyncio.timeout(5):
                    while not first.closed:
                        await asyncio.sleep(.03)
                self.assertEqual(view.state, "running")
                self.assertFalse(second.requests)
                view.display = True
                await pilot.pause()
                async with asyncio.timeout(5):
                    while view.byte_offset != len(second.output):
                        await asyncio.sleep(.03)
                self.assertIn(f"read {len(first.output)}".encode(), second.requests)
                self.assertIn("hello more", view.render().plain)
            self.assertTrue(second.closed)

    async def test_cached_rows_track_cursor_erase_scroll_resize_and_gap(self):
        app = Fixture()
        with patch.object(TerminalView, "follow"):
            async with app.run_test(size=(36, 6)) as pilot:
                view = app.query_one(TerminalView)
                view.vt.resize(6, 36)
                view.state = "running"
                view.focus()
                await pilot.pause()
                for data in [b"\x1b[31maaaa\x1b[0m\r\nbbbb", b"\x1b[1;1H", b"\x1b[1;3H",
                             b"\x1b[?25l", b"\x1b[K", b"\x1b[6;1H\r\nscroll", b"\x1b[2J"]:
                    view.stream.feed(data)
                    cached = view.render()
                    view._rendered_rows.clear()
                    fresh = view.render()
                    self.assertEqual((cached.plain, cached.spans), (fresh.plain, fresh.spans))
                view.consume(b"200 205 running\nhello")
                await pilot.resize_terminal(25, 5)
                self.assertTrue(view.render().plain.startswith("hello"))
                self.assertEqual(len(view.render().plain.splitlines()[0]), 25)


class DelayedMountTest(IsolatedAsyncioTestCase):
    async def test_reader_survives_a_yielding_mount_handler(self):
        class SlowView(TerminalView):
            async def on_mount(self, event):
                event.prevent_default()
                super().on_mount()
                await asyncio.sleep(.02)

        class Fixture(App):
            def compose(self):
                yield SlowView(Path("fixture"), "17")

        bridge = MockBridge()
        app = Fixture()
        with patch("cdesk.terminal_view.Bridge", return_value=bridge):
            async with app.run_test() as pilot:
                view = app.query_one(SlowView)
                async with asyncio.timeout(3):
                    while view.state == "connecting":
                        await pilot.pause(.02)
                self.assertEqual(view.state, "running")
                self.assertGreater(view.byte_offset, 0)
        self.assertTrue(bridge.closed)
