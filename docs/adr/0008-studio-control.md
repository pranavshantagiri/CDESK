# 0008 / Optional Agent Studio control screen

Agent Studio runs Claude Code workers in parallel and records their state under `<studio>/.runtime` as described in its `docs/CONTROL.md` (v1). Users wanted to watch and steer those workers from CDESK without switching tools.

F9 opens a Studio screen. It reads `workers/<id>.json` and the tail of `workers/<id>.jsonl`, hides workers idle for more than 24 hours and lists running workers first. It writes nothing except single appended lines in `control.jsonl` with `by = "cdesk"`. Agent Studio's hooks apply those orders at each worker's next tool call. Enter on a department worker looks up its cdeskd host in the project's `.studio/departments.json` and opens it in the F8 workstation.

The studio folder defaults to `~/Desktop/agent-studio`. An optional `~/.cdesk/studio.toml` with `path = '...'` overrides it. A missing folder shows a short message. No other screen depends on it.

Alternatives considered:

- Importing `bridge/runtime.py` from the studio. This would execute code from another project inside CDESK and couple both release cycles. The client reimplements about 100 lines of reading and appending instead.
- Calling the studio's MCP bridge or `studioctl`. This needs a running process or a Python environment we do not control. Plain files keep CDESK local-first (P01) and keep Claude an adapter (P02).
- Rewriting worker files to change state. Only the worker's own hook writes its file. An append-only order log avoids races and keeps an audit trail (P03, P07).

Consequences: the file format is an external contract. A v2 format may need a matching change here. Orders are advisory. A worker that is thinking without tools continues until its next tool call, and the screen reports the order as sent rather than applied (P11). Polling every two seconds stops while the screen is hidden or the redirect box is open.

v2 note: the screen also reads the optional `usage-summary.json`, `usage/<id>.json`, `budget.jsonl` and worker `receipts` from CONTROL.md v2 (read-only; every file may be absent). Spend is an API-list-price estimate and is always labelled "API-equivalent". Budget pauses are ordinary `pause` orders, so the existing `r` and `R` resume them by appending `resume`; a later `resume` on a worker id wins over an earlier `pause` on its project, department or `all` in the file-order fold. The state `redirected` (held until the orchestrator acks) is shown as a count in the header.
