# 0024. Check a selected workspace before leaving Home

2026-12-23 · Phase 1

The user wants one Enter to resume in the original project. A real F3 A/B/A Windows probe found 50 records each time, 44 with existing working directories. The other six would close the picker and only then fail in launch_command. No prompt or account changes were required to reproduce the missing folders.

Use the existing [Path.is_dir](https://docs.python.org/3/library/pathlib.html#pathlib.Path.is_dir) check on selection only. Preserve the [native resume argument](https://code.claude.com/docs/en/cli-reference) and repeat the guard at launch in case the directory disappears. Do not scan every path on each keystroke or silently fall back to another project. Keep the query and other choices available on failure. A disconnected network path can still delay a synchronous check. Revisit asynchronous checks if that shows up in use.
