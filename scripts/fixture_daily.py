"""Offline client for check_daily.py running inside the actual ConPTY host."""
import os
from pathlib import Path
import sys

profile = Path(os.environ["CLAUDE_CONFIG_DIR"])
assert sys.argv[1:] == ["--resume", (profile / "expected").read_text()]
assert Path.cwd() == profile / "café workspace"
print("ready", profile.name)
for line in sys.stdin:
    print("reply", profile.name, line.strip())
