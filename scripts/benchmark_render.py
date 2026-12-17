"""Compare incremental and full terminal redraws without a live subprocess."""
from pathlib import Path
from statistics import median
from time import perf_counter

from textual.geometry import Size

from cdesk.terminal_view import TerminalView


class Sample(TerminalView):
    @property
    def content_size(self):
        return Size(132, 38)


def measure():
    view = Sample(Path("fixture"), "123")
    view.vt.resize(38, 132)
    rows = b"".join(f"\x1b[{i};1H\x1b[36mline {i:02d} \x1b[0m".encode() + b"x" * 110
                    for i in range(1, 39))
    view.stream.feed(rows)
    view.render()
    for workload in ("single", "full"):
        samples = []
        for i in range(101):
            if workload == "full":
                view.stream.feed(rows)
            text = f"step {i:03d}"
            view.stream.feed(b"\x1b[20;1H" + text.encode())
            start = perf_counter()
            actual = view.render()
            samples.append((perf_counter() - start) * 1000)
            assert actual.plain.splitlines()[19].startswith(text)
        print(f"{workload} median {median(samples):.3f} ms, p95 {sorted(samples)[95]:.3f} ms")


if __name__ == "__main__":
    measure()
