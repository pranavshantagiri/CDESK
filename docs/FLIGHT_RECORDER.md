# Find a failure with Flight Recorder

Use the development branch on Windows. Early Alpha 2 predates this feature.

1. Launch CDESK in a trusted project. Press **Ctrl+T**, then **N** for a model or **F2** for a shell. Ordinary launches skip recording.
2. Work normally and exit the foreground client. For a quick test in a new recorded shell, type `exit 7`.
3. Reopen CDESK, press **Ctrl+T** and select the newest run with **Enter**. Press **F6** to cycle through failures. Check the exit code and compare the two Git summaries. **F5** refreshes and **Esc** goes back.
4. Press **E** to save JSON in `~/.cdesk/reports`. **Delete** then **Y** removes the local recording. Remove exported copies separately.

## What the evidence means

Git reports the commit and changed path count across the worktree. Other writers can affect this count. Missing snapshots can mean there is no repository or the scan exceeded its limits. The recorder saves no filenames, terminal text, prompts or tool arguments.

Only the direct process is sampled, initially at launch, after one second and then every five seconds. Unchanged readings are skipped. CPU time is cumulative. Sampled memory can miss peaks and excludes child processes and model servers. An interrupted supervisor can leave a run without an exit.

The local database at `~/.cdesk/recordings.sqlite3` is shared across accounts under one Windows user. It holds up to 100 runs with 1,000 events each. Check `dropped` in JSON before interpreting a gap. Review timestamps, commit IDs and reported usage before sharing a report.

## Optional hooks

Recorded Claude launches request [tool completion and failure hooks](https://code.claude.com/docs/en/hooks) through [per-run settings](https://code.claude.com/docs/en/cli-reference). Client settings may block them. CDESK leaves your status line alone. If you forward [status line JSON](https://code.claude.com/docs/en/statusline) to the hook, context counts and estimated cost are separate from reported usage.

A cooperating tool can send one JSON object per invocation on standard input. For example, from a recorded cmd.exe shell, adjust the source paths below.

```bat
echo {"kind":"tool","fields":{"tool":"test","status":"failed"}}| "C:\CDESK\.venv\Scripts\python.exe" -I "C:\CDESK\clients\textual\cdesk\recorder.py" hook
```

For a portable development build, replace the command after the pipe with `"C:\CDESK\cdesk-ui.exe" --record-hook` using the extracted executable path.

For a usage snapshot send `{"kind":"usage","fields":{"input_tokens":120,"output_tokens":45,"context_used":165,"context_limit":8192,"cost_usd":0.01}}`. The summary uses the latest value per field. Absent values remain unknown. A shell alone cannot infer which command failed. Any process inheriting `CDESK_RECORDING` can submit events, so treat these reports as diagnostic information.

Run `.venv\Scripts\python.exe scripts\check_recording.py` from the repository to reproduce the offline shell check.
