# Performance checkpoints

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

## Next checkpoint, phases 3 and 4

Repeat these checks and measure one and four sessions of the same workload in standalone clients and CDESK. Include client, host, UI and inference CPU and memory separately. Record cold launch, idle time, typing responsiveness, reconnect and large worktree costs. Track unresolved comparisons in [issue 5](https://github.com/pranavshantagiri/CDESK/issues/5).
