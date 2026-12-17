"""Measure a warm picker refresh without reading any user history."""
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
import tracemalloc
from uuid import UUID

from cdesk.sessions import recent


def measure():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for n in range(1000):
            project = root / str(n % 20)
            if n < 20:
                project.mkdir()
            key = str(UUID(int=n))
            (project / f"{key}.jsonl").write_text(json.dumps({
                "sessionId": key, "type": "user", "cwd": str(project),
                "message": {"content": "synthetic benchmark"},
            }))
        cache = {}
        expected = recent(root, cache)
        assert len(expected) == 50
        samples = []
        for _ in range(15):
            start = perf_counter()
            result = recent(root, cache)
            samples.append((perf_counter() - start) * 1000)
            assert result == expected
        tracemalloc.start()
        recent(root, cache)
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        print(f"Median of 15 warm scans {median(samples):.2f} ms, peak {peak/1024:.1f} KiB")


if __name__ == "__main__":
    measure()
