# Performance checkpoints
## 2026-12-23 / Home animation sample

Windows, Python 3.13, Textual 8.2.8. The previous mark-only Home had no scene generation. Repeat 1,000 calls per scene with timeit, each building three motion.particles maps for 25×34, 96×20 and 25×34 at frame 23 on Tokyo black, with plane indices 0 through 2. Mean combined milliseconds were 0.0014 for Off, 0.1852 for Snow, 0.1414 for Rain, 0.1470 for Sparks and 0.1465 for Fireflies. The live timer stops after 64 frames at four frames per second. This measures generation only, excluding composition, output and battery use. No new phase pair was completed.


After two completed numbered phases, measure before expanding scope. Use the same machine, fixture and build mode. Repeat both versions, record the spread and preserve the benchmark. Investigate regressions before proceeding. Distinguish allocations, process working set and whole-machine usage.

## Checkpoint 1, phases 1 and 2

Retrospective pass during phase 3, Windows x64 with Python 3.13.7. The baseline is 78feb1a. This pass covers the picker and terminal supervision. Signed-in checks remain open.

Run from the repository root after setup.

```powershell
$env:PYTHONPATH = 'clients/textual'
.\.venv\Scripts\python scripts/benchmark_picker.py
cargo build --release --locked -j 1
.\.venv\Scripts\python scripts/stress_terminals.py --seconds 60
```

The picker benchmark generates 1,000 disposable sessions across 20 directories and warms a 50-result cache. Each timing is the median of 15 scans. A separate scan measures peak traced Python allocations. In baseline, changed, changed, baseline order the results were:

| Version | Median milliseconds | Peak KiB |
|---|---:|---:|
| Baseline | 69.82 | 1047.8 |
| Changed | 41.64 | 215.4 |
| Changed | 41.84 | 215.4 |
| Baseline | 58.17 | 1078.0 |

The sidebar test simulates 15 four-second timer ticks after an initial populated list. Unchanged hosts require five launches instead of fifteen. A hidden sidebar requires zero. F4 checks immediately. The Git preview limits each command to 1 MiB plus one probe byte before decoding. Git itself can still use memory computing a diff.

The stress script repeatedly opens four separate bridges, resizes each shell, writes synthetic output, checks markers and exits its own hosts. Use 1800 seconds for the extended run and monitor process memory independently. This does not exercise interactive pane rendering.

Run `.\.venv\Scripts\python scripts/check_daily.py` after building the release daemon for the two-profile workflow. The test uses real ConPTY hosts, scripted Textual input and an offline substitute for Claude. It verifies the session ID, profile, Unicode working directory, typed replies and unmodified histories. It does not test provider authentication.

## Checkpoint 2, phases 3 and 4

Measured on Windows x64 with Python 3.13, Git 2.44 and a release Rust host. Compare db17c66 with 7706d93 and 869d346. The same machine also ran a terminal stress check. Timings include background load, so use process counts to distinguish structural savings from timing noise. Repeat using the environment above.

```powershell
.\.venv\Scripts\python scripts/benchmark_render.py
.\.venv\Scripts\python scripts/benchmark_worktrees.py --direct
.\.venv\Scripts\python scripts/benchmark_hosts.py --seconds 60
.\.venv\Scripts\python scripts/check_isolation.py
```

### Rendering and Git

The 132 by 38 render fixture uses 101 draws per workload with repeated text and two styles. The numbers exclude terminal parsing and physical display. For a single changed line the median fell from 6.81 to 0.70 ms and p95 from 9.47 to 0.83 ms. For a full refresh the median fell from 6.49 to 4.46 ms and p95 from 9.18 to 5.77 ms. Cursor movement, scrolling, erase, hidden reconnect, dropped history and resizing have regression coverage.

Git medians in milliseconds and ranges over five uncached operations each, using a disposable repository with 1,000 tracked files. For the old implementation run the same benchmark script without `--direct` to include the redundant UI lookup.

| Worktrees | Operation | Before | After | Git launches |
|---|---|---:|---:|---:|
| 1 | List | 335 (330–352) | 221 (171–281) | 3 to 2 |
| 1 | Validate | 697 (676–977) | 438 (288–460) | 6 to 3 |
| 1 | Inspect | 2639 (2312–3274) | 1064 (959–1152) | 10 to 7 |
| 20 | List | 404 (388–665) | 284 (246–304) | 3 to 2 |
| 20 | Validate | 726 (693–880) | 383 (365–468) | 6 to 3 |
| 20 | Inspect | 1897 (1870–2245) | 1044 (979–1086) | 10 to 7 |

The launch benchmark includes the earlier redundant lookup for a controlled API comparison. The original UI launch already skipped it, so the actual terminal launch path fell from five Git calls to three. Checks still run on each action. The picker benchmark repeated during the soak at 131 ms and 215 KiB. Allocation matched checkpoint 1 but wall time was slower under load. Repeat on an idle system before attributing that difference to code.

### Idle working set and interaction

The fixture compares identical idle cmd.exe processes, one or four at a time, with one visible pane. It uses a headless Textual pilot, synthetic host lists and a 60-second sleep plus sampling overhead. The UI includes the test harness. Columns show final MiB of working set followed by CPU seconds during each window. Summed working sets can count shared pages more than once. Windows console infrastructure and inference are excluded.

| Processes | One shell | Four shells |
|---|---:|---:|
| Standalone shells | 10.32 / 0 | 41.22 / 0 |
| Hosted shells | 10.32 / 0 | 41.25 / 0 |
| Rust hosts | 6.27 / 0.016 | 25.07 / 0.078 |
| Textual UI | 57.55 / 0.188 | 63.83 / 0.141 |
| Surviving bridges | 5.07 / 0.078 | 5.07 / 0.125 |

Four bridges formerly occupied 20.22–20.23 MiB across two baseline runs. The changed run started at 20.38 MiB and ended at 5.07 MiB with only the visible bridge. CPU for retired bridges is excluded. This trades cold tab reopen time for idle savings. One shell retains its bridge. Measured elapsed times below are single samples, including process startup, polling and scheduling. Host start includes a separate input and read client. Attach includes the test app opening F8.

| Sessions | Standalone start to marker | Hosted start to marker | UI attach | Echo | Reconnect |
|---|---:|---:|---:|---:|---:|
| 1 | 104 ms | 313 ms | 1053 ms | 173 ms | 322 ms |
| 4 | 388 ms | 1408 ms | 2047 ms | 156 ms | 241 ms |

This is a shell comparison. [Issue 5](https://github.com/pranavshantagiri/CDESK/issues/5) still requires matched OpenCode projects, providers and inference. Authenticated workflow testing remains separate. Repeat after phases 5 and 6.

### Extended terminal check

On December 18, 2026, four disposable release hosts completed a 30-minute run with 15,547 bridge reconnect and resize cycles and 192,168,183 output bytes. No gaps or mixed markers were detected. All four hosts exited. A separate real F8 run restored a hidden pane, resized the split, verified isolated input, reopened both hosts and cleared them after exit. The earlier interrupted attempt timed out across a system clock jump and is excluded.

Across 60 roughly 30-second Windows process samples the combined host working set went from 25.86 to 24.28 MiB. Private memory rose from 5.38 to 6.11 MiB. Handle counts ranged from 340 to 348 and finished at 340. These figures exclude child shells, ConPTY, UI and transient bridges. Track private memory in a longer run before drawing conclusions about steady state.

## Implementation references

The [Python directory entry documentation](https://docs.python.org/3.13/library/os.html#os.DirEntry.stat) explains which metadata Windows can reuse and when file identity needs another check. The [Textual worker guide](https://textual.textualize.io/guide/workers/) informed the background scan and UI thread separation. The [Python subprocess documentation](https://docs.python.org/3.13/library/subprocess.html#subprocess.Popen.communicate) describes memory limits of buffered capture.

After building a trusted local ZIP, run `.\.venv\Scripts\python scripts/verify_portable.py` from the repository root. This extracts the archive under a temporary path with spaces and restricts the child PATH to System32. The Windows workflow repeats extraction on a fresh hosted runner with a system-only PATH. Development tools are preinstalled on that image, so a separate unprovisioned machine remains a distinct check in issue 10.

Run `.\.venv\Scripts\python scripts/check_workstation.py` after building the debug daemon. The fixture waits past the hidden-tab grace period, restores split view, resizes both panes, checks input routing, reopens the surviving terminals and clears their finished hosts. Only its own test IDs are targeted.
