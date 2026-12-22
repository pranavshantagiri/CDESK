"""A live, detachable view of one CDESK terminal."""
import asyncio
from contextlib import suppress
from functools import lru_cache
from pathlib import Path
import re

import pyte
from rich.style import Style
from rich.text import Text
from textual import events
from textual.message import Message
from textual.widget import Widget


HIDDEN_GRACE_SECONDS = 8


class Bridge:
    """One local subprocess per view. No extra processes per keystroke or poll."""

    def __init__(self, exe, host):
        self.exe = exe
        self.host = host

    async def __aenter__(self):
        self.process = await asyncio.create_subprocess_exec(
            self.exe, "bridge", self.host, stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        )
        return self

    async def __aexit__(self, *_):
        self.process.stdin.close()
        with suppress(BrokenPipeError, ConnectionResetError):
            await self.process.stdin.wait_closed()
        try:
            await asyncio.wait_for(self.process.wait(), timeout=1)
        except TimeoutError:
            self.process.kill()
            await self.process.wait()

    async def request(self, body):
        if len(body) > 4096:
            raise ValueError("Oversized terminal request")
        async with asyncio.timeout(8):
            self.process.stdin.write(len(body).to_bytes(4, "little") + body)
            await self.process.stdin.drain()
            size = int.from_bytes(await self.process.stdout.readexactly(4), "little")
            if not 1 <= size <= 96 * 1024:
                raise ValueError("Bad terminal response length")
            reply = await self.process.stdout.readexactly(size)
            if reply[0] != 0:
                raise OSError("Terminal request failed")
            return reply[1:]


def frame(data):
    header, sep, body = data.partition(b"\n")
    match = re.fullmatch(rb"([0-9]{1,20}) ([0-9]{1,20}) (running|exit=[0-9]{1,10})", header)
    if not sep or not match or int(match[2]) - int(match[1]) != len(body):
        raise ValueError("Malformed read response")
    return int(match[1]), int(match[2]), match[3].decode("ascii"), body


KEYS = {
    "enter": "\r", "backspace": "\x7f", "escape": "\x1b", "tab": "\t",
    "shift+tab": "\x1b[Z", "home": "\x1b[H", "end": "\x1b[F",
    "insert": "\x1b[2~", "delete": "\x1b[3~", "pageup": "\x1b[5~",
    "pagedown": "\x1b[6~", "ctrl+space": "\x00",
}
ARROWS = {"up": "A", "down": "B", "right": "C", "left": "D"}


def key_bytes(event, application=False):
    key = event.key
    if key in ARROWS:
        return (("\x1bO" if application else "\x1b[") + ARROWS[key]).encode()
    if key in KEYS:
        return KEYS[key].encode()
    if re.fullmatch(r"ctrl\+[a-z]", key):
        return bytes([ord(key[-1]) - 96])
    if key.startswith("alt+") and len(key) == 5:
        return b"\x1b" + key[-1].encode()
    return (event.character or "").encode("utf-8", "replace")


def color(name):
    if name == "default":
        return None
    if re.fullmatch("[0-9a-fA-F]{6}", name):
        return "#" + name
    # pyte 0.8.2 spells bright magenta's background color "bfightmagenta".
    return name.replace("bfight", "bright").replace("brown", "yellow").replace("bright", "bright_")


@lru_cache(maxsize=1024)
def cell_style(attrs, cursor):
    fg, bg, bold, italic, underline, strike, reverse, _ = attrs
    return Style(color=color(fg), bgcolor=color(bg), bold=bold, italic=italic,
                 underline=underline, strike=strike, reverse=reverse != cursor)


class TerminalView(Widget, can_focus=True):
    """Only the active screen and visible panes poll for new output."""

    DEFAULT_CSS = """
    TerminalView { width: 1fr; height: 1fr; overflow: hidden hidden; }
    """

    class StateChanged(Message):
        def __init__(self, view, state):
            self.view = view
            self.state = state
            super().__init__()

        @property
        def control(self):
            return self.view

    def __init__(self, exe: Path, host: str, **kwargs):
        super().__init__(**kwargs)
        self.exe = exe
        self.host = host
        self.state = "connecting"
        self.byte_offset = 0
        self.vt = pyte.Screen(80, 24)
        self.stream = pyte.ByteStream(self.vt)
        self._rendered_rows = {}
        self._typed = bytearray()
        self._wake = asyncio.Event()
        self._reader = None

    def update_state(self, state):
        if state != self.state:
            self.state = state
            self.post_message(self.StateChanged(self, state))
            self.refresh()

    def on_mount(self):
        # Mount handlers can yield before Textual marks the widget mounted.
        # A task started here could exit its is_mounted loop before the first read.
        self.call_later(self.start_reader)

    def start_reader(self):
        if self.is_mounted and self._reader is None:
            self._reader = asyncio.create_task(self.follow())

    async def on_unmount(self):
        # Wait for the local bridge to release its pipes before closing the
        # Windows event loop. The independently hosted terminal stays alive.
        if self._reader is None:
            return
        self._reader.cancel()
        with suppress(asyncio.CancelledError):
            await self._reader

    def on_show(self):
        self._wake.set()

    def on_resize(self):
        self._wake.set()

    def on_focus(self):
        self.refresh()

    def on_blur(self):
        self.refresh()

    def enqueue(self, data):
        if self.state not in ("connecting", "running"):
            return
        if len(self._typed) + len(data) > 1024 * 1024:
            self.notify("Input too long. Paste a smaller section.", severity="warning")
            return
        self._typed.extend(data)
        self._wake.set()

    def on_key(self, event: events.Key):
        if re.fullmatch(r"f([1-9]|1[0-2])|ctrl\+(right_square_bracket|\])", event.key):
            return
        event.stop()
        event.prevent_default()
        self.enqueue(key_bytes(event, (1 << 5) in self.vt.mode))

    def on_paste(self, event: events.Paste):
        event.stop()
        event.prevent_default()
        data = event.text.encode("utf-8", "replace")
        if (2004 << 5) in self.vt.mode:
            data = b"\x1b[200~" + data + b"\x1b[201~"
        self.enqueue(data)

    def consume(self, data):
        start, end, state, body = frame(data)
        if start != self.byte_offset:
            # The host retained only a suffix. Discard incomplete UTF-8 and VT state.
            self.vt.reset()
            self._rendered_rows.clear()
            self.stream = pyte.ByteStream(self.vt)
        self.byte_offset = end
        if body:
            self.stream.feed(body)
            self.refresh()
        self.update_state(state)
        return bool(body)

    async def follow(self):
        try:
            while self.is_mounted:
                while not self.display:
                    self._wake.clear()
                    await self._wake.wait()
                async with Bridge(self.exe, self.host) as bridge:
                    if not await self._follow_visible(bridge):
                        return
                # The host retains its output. Reopen at byte_offset on show.
                self._rendered_rows.clear()
        except (OSError, ValueError, asyncio.IncompleteReadError, IndexError, KeyError):
            self.update_state("disconnected")

    async def _follow_visible(self, bridge):
        dimensions = None
        delay = .05
        exit_seen = False
        while self.is_mounted:
            self._wake.clear()
            size = self.content_size
            active = (self.screen is self.app.screen and self.is_on_screen
                      and self.visible and self.display and size.width and size.height)
            if active:
                if dimensions != size:
                    dimensions = size
                    self._rendered_rows.clear()
                    self.vt.resize(size.height, size.width)
                    self.vt.ensure_hbounds()
                    self.vt.ensure_vbounds()
                    self.refresh()
                    await bridge.request(f"resize {size.height} {size.width}".encode())
                typing = bool(self._typed)
                if typing:
                    chunk = self._typed[:4000]
                    del self._typed[:len(chunk)]
                    await bridge.request(b"input " + chunk)
                output = self.consume(await bridge.request(f"read {self.byte_offset}".encode()))
                delay = .035 if output or typing else min(.45, delay * 1.6)
                if self.state.startswith("exit="):
                    if exit_seen and not output:
                        return
                    exit_seen = True
                    delay = .2
                if self._typed:
                    continue
            if not self.display:
                try:
                    await asyncio.wait_for(self._wake.wait(), HIDDEN_GRACE_SECONDS)
                except TimeoutError:
                    if not self.display:
                        return True
                continue
            try:
                await asyncio.wait_for(self._wake.wait(), delay if active else .35)
            except TimeoutError:
                pass

    def render(self):
        # Render terminal cells as literal Rich text. No VT bytes, OSC titles,
        # hyperlinks or raw markup from the child are forwarded to the console.
        output = Text(no_wrap=True, overflow="crop")
        cursor = self.vt.cursor
        focused = self.has_focus and not cursor.hidden and self.state == "running"
        width = min(self.vt.columns, self.content_size.width)
        height = min(self.vt.lines, self.content_size.height)
        for y in range(height):
            if y:
                output.append("\n")
            caret = cursor.x if focused and y == cursor.y else None
            saved = self._rendered_rows.get(y)
            if y not in self.vt.dirty and saved and saved[:2] == (width, caret):
                for value, style in saved[2]:
                    output.append(value, style=style)
                continue
            line = self.vt.buffer[y]
            row = []
            span = []
            current = None
            previous = None
            for x in range(width):
                cell = line[x]
                if cell == previous and x != caret and x - 1 != caret:
                    span.append(span[-1])
                    continue
                previous = cell
                style = cell_style(cell[1:], x == caret)
                if current is not style:
                    if span:
                        row.append(("".join(span), current))
                    span = []
                    current = style
                span.append(cell.data if cell.data.isprintable() else " ")
            row.append(("".join(span), current))
            self._rendered_rows[y] = (width, caret, row)
            self.vt.dirty.discard(y)
            for value, style in row:
                output.append(value, style=style)
        return output
