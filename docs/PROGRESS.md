# CDESK progress log

[Roadmap](../ROADMAP.md) · [Changelog](../CHANGELOG.md) · [Benchmarks](PERFORMANCE.md) · [Design decisions](adr/) · [GitHub issues](https://github.com/pranavshantagiri/CDESK/issues)

## 2026-12-23 · Current position

[Early Alpha 4](https://github.com/pranavshantagiri/CDESK/releases/tag/v0.3.0-alpha.4) includes [embedded agent selection](MODELS.md), [provider setup](MODELS.md#add-a-provider), compact project navigation with optional motion, a black neon Tokyo theme, four accent palettes and [Windows installation options](../README.md#install-on-windows-x64). Native Claude onboarding and reconnect passed locally. The [hosted upgrade](https://github.com/pranavshantagiri/CDESK/actions/runs/51261824987) from Alpha 3 to Alpha 4 passed, including the selected skin and shell lifecycle. The branch distinguishes connection, write and reply failures. Local portable shutdown remains intermittent. Authenticated handoff and live gateway validation remain open.

The branch preserves the picker when a workspace is unavailable and adds [quiet Home scenes](adr/0023-motion.md) and menu fades. Phase 1 profile switching, resume and project MCP discovery are the active [Priority 0](../ROADMAP.md) work. The [expanded master plan](PROJECT_SPEC.md) keeps the session graph gate and requires per-feature research and probes.

The published Windows ZIP includes optional GitHub cloning, Ctrl+T Flight Recorder, Ctrl+O Git worktrees, F12 status controls and the optimization passes below. Scoop points to the checksum-pinned preview. Direct URL installation and update lookup passed on a second clean runner. The first stable upgrade remains open.

| Area | Verified | Remaining |
|---|---|---|
| Phase 1 · Sessions and accounts | Separate profile histories and resume arguments in fixtures | Two live accounts and resume in the original project |
| Phase 2 · Persistent runtime | Native Windows detach, resize and reconnect under sustained output | Track long-run private memory |
| Phase 3 · Workstation | Split input, restart, status controls and four fixture reconnects | Signed-in conversation in an already trusted workspace |
| Phase 4 · Git isolation | Three simultaneous shell workers in separate worktrees | Repeat with live provider agents |
| Phase 5 / Flight Recorder | Foreground recording, review and export | [Live agent hook validation](https://github.com/pranavshantagiri/CDESK/issues/13) |
| Optimization | Checkpoints 1 and 2 measured | Repeat after phases 5 and 6, before phase 7 |

## 2026-12-23 / Resume without losing the search

[Phase 1 decision](adr/0024-resume.md). The Windows Home → F3 → Claude A/B/A check saw 50 shared records on each pass. All 44 existing directories per pass matched the planned resume paths and IDs. The shell profile stayed unchanged. Six unavailable directories prompted the new guard for list, input and F6 selections. The [regression](../clients/textual/tests/test_picker.py) selects a working chat after a failed selection. Native status reported one signed-in profile and one signed-out profile. [Two live accounts](https://github.com/pranavshantagiri/CDESK/issues/1) and [authenticated resume](https://github.com/pranavshantagiri/CDESK/issues/2) remain open. No trust or authentication changes.

The first source suite caught a timer firing as Home unmounted. Guarded teardown and reran the failing skin test plus missing-directory recovery. All 146 source tests passed on the final run. The [daily workflow](../scripts/check_daily.py) passed with synthetic identities and the release daemon. Refreshed the local uv developer install and verified cdesk --version outside the checkout. The package still reports 0.3.0a4. No GitHub release.

## 2026-12-23 / Selectable Home scenes and Phase 2 recheck

Branch only. [Motion tests](../clients/textual/tests/test_motion.py) exercise clipped single-cell frames, preference rollback, timer termination, link readability and typing. A Windows headless probe checked 52×18, 100×30 and 150×34. Wide terminals use both margins. [Frame costs](PERFORMANCE.md) exclude terminal I/O. The first discovery command loaded a stale wheel, so use PYTHONPATH=clients/textual before unittest discovery.

The native [Claude smoke check](../scripts/check_claude.py) attached two successive viewers to the same temporary onboarding process, resized it through F8 and verified survival after detach. All 11 daemon tests passed. The Phase 2 reconnect gate remains passed. Authenticated chat and portable shutdown remain separate checks.

## 2026-12-23 / Home motion and local model checks

[Motion decision](adr/0019-alpha3.md). A short highlight crosses the existing Home mark on startup or folder selection. The first project test caught a timer firing after screen teardown. Bound it to the mark and guarded shutdown. All eight skin and project tests passed on rerun. No continuous animation.

Ran scripts/check_ollama.py with a disposable server, cloud disabled and external HTTP proxies pointed at an unavailable port. Qwen2.5 Coder 0.5B and Qwen3 0.6B generated replies. Discovery noticed shutdown and recovered after restart. This does not prove machine-wide network isolation. Claude Code 2.1.356 showed one signed-in and one signed-out profile without confirmed CDESK trust. Codex 0.179.0 reported ChatGPT sign-in. OpenCode 1.18.18 reported a stored credential. No live handoff or trust change.

## 2026-12-23 / Gateway preflight

The local OpenCode CLI received streamed fixture replies for both saved preset aliases. Eleven tests passed after waiting for the palette transition in the keyboard test. Tests simulate missing credentials, refusals, invalid JSON, redirects and HTTP 401, 403, 404, 429 and 500. The optional [live check](../scripts/check_provider.py) sends a single fixed request without a project or fallback. FreeLLMAPI and Neon credentials and model choices were unavailable during this pass. [Live verification remains open](https://github.com/pranavshantagiri/CDESK/issues/7).

## 2026-12-23 / Early Alpha 3 candidate

Bumped the Rust and Python packages together. The Windows archive now includes Python version metadata and verifies its provider menu, Neon form and version before packaging. The Scoop generator accepts an explicit newer preview and rejects version regressions. Publication and the hosted upgrade test are pending.

## 2026-12-23 / Initialize Scoop directories on the clean Windows runner

The first hosted run stopped during Scoop initialization. Its checkout expected a shims directory from the installer. Seed the directory structure and provide the pinned CLI on PATH before invoking it. No package was installed in that run.

## 2026-12-23 / Compare the versioned Scoop executable after a preview upgrade

Both versions installed and the shim, version and UI smoke checks passed. Starting the daemon through Scoop's current directory junction timed out. Compare the same binary via its physical version directory to isolate the issue. Keep the junction path open for investigation.

## 2026-12-23 / Early Alpha 3 published

Published v0.3.0-alpha.3 from 6e4dea3. All 135 client tests passed in 192.261 seconds locally. Rust formatting and 16 Rust tests passed. The [Windows build and verification](https://github.com/pranavshantagiri/CDESK/actions/runs/51154076907) passed the packaged UI, shell and reconnect checks. The uploaded ZIP and Scoop SHA-256 match the verified artifact. The installed uv client reports 0.3.0a3 and passed a headless Home and Neon form check. Local ZIP checks passed reconnect but reported an executable lock or a missing host during shutdown. One startup timed out. The fixed extraction path also reported a missing host on stop. No test hosts remained. [Windows follow-up](https://github.com/pranavshantagiri/CDESK/issues/10). Added a separate hosted Scoop upgrade test using a local manifest path and published archives.

## 2026-12-23 / Early Alpha 4 junction fix candidate

The [first upgrade](https://github.com/pranavshantagiri/CDESK/actions/runs/51156527398) installed Alpha 3 and retained preferences but timed out starting a shell through the current junction. [The physical path passed](https://github.com/pranavshantagiri/CDESK/actions/runs/51156896042). Reproduced the timeout locally before changing executable comparison. The new local build started through the same junction, returned running status and passed resize and read. Local shutdown still reported a missing host. The installed Alpha 3 launch took 53 seconds, above the previous 25-second client allowance. Allow up to 90 seconds for a cold start. The portable probe now waits briefly for a successful stop to release its temporary executable. All five distribution tests passed.

## 2026-12-23 / Early Alpha 4 published

Published [v0.3.0-alpha.4](https://github.com/pranavshantagiri/CDESK/releases/tag/v0.3.0-alpha.4) from bc0d4ba. All 17 local Rust tests passed. The [Windows build](https://github.com/pranavshantagiri/CDESK/actions/runs/51157632479) passed including shell startup through a junction, status through the physical path, resize, read and shutdown. Verified the uploaded ZIP digest before updating the Scoop pin. Reinstalled the uv client and verified 0.3.0a4, the bundled daemon, Home panels and the Neon form from outside the checkout. The first local portable check completed shutdown but found the UI executable locked during temporary directory cleanup. The upgrade workflow now tests Alpha 3 to Alpha 4 through both directory paths.

## 2026-12-23 / Preview upgrade verified

The [Windows Scoop job](https://github.com/pranavshantagiri/CDESK/actions/runs/51261824987) upgraded both published archives through a local manifest file, verified the installed command and retained skin, started a host through the current junction, checked status via the physical path, resized, reconnected and stopped it. A stable upgrade and raw URL refresh are separate checks. All 136 local client tests passed in 161.986 seconds. The Alpha 4 ZIP passed shutdown once before cleanup hit a UI executable lock. A repeat passed the UI and reconnect but returned Windows error 2 at stop. No test hosts remained. Keep [#10](https://github.com/pranavshantagiri/CDESK/issues/10) open. The branch verification helper now retries temporary folder cleanup for up to 15 seconds. Five targeted distribution tests passed. No runtime or published asset change.

## 2026-12-23 / README installation coverage

Added an independent Windows job for the exact manifest URL in the README. The existing staged-manifest job covers a version change. The direct job checks initial installation, an update request, the shim version, preference retention and shell lifecycle without rewriting a local manifest.

## 2026-12-23 / Research before implementation

Integrated the developer workflow proposals into the existing master plan. [Tool inventory](TOOL_RESEARCH.md) includes a local ripgrep probe. [Agent architecture research](AGENT_RESEARCH.md) compares context packing, handoff, approvals, deterministic utilities and local AI. The new research loop applies to each feature. These plans do not ship new integrations or advance the phase count.

## 2026-12-23 / Shutdown diagnostics

Branch only. [Decision](adr/0020-shutdown.md). Preserve earlier verification failures if stop fails too. Show stop progress and give this operation a longer bounded timeout. 21 client tests and 11 daemon tests passed. Six debug shell cycles and one optimized cycle completed status, resize, read and stop. A request to nonexistent PID 0 reported a connection failure before sending. No reproduction of the intermittent missing-host failure in these runs. Keep #10 open.

## 2026-12-23 / Phase 1 account checks

The [local profile probe](adr/0022-phase1.md) confirmed two profiles sharing one history directory. Native sign-in status across A/B/A was signed in, signed out, signed in. Validated 44 original-directory launch plans per pass without starting a conversation. Home and the agent selector now flag shared roots. Checked sign-in results stay on each account row. All 25 targeted tests passed. Two authenticated accounts and a live resume remain unverified. Also mapped MCP operations to the capability and approval gates.

## 2026-12-23 / Project MCP inventory and profile round trip

On the branch, F4 searches local Claude, Codex and OpenCode MCP declarations. [Design and upstream formats](adr/0022-phase1.md). The full client run passed 141 tests in 172.673 seconds. The expanded account and library subset passed all seven tests, including an additional physical directory identity case. Corrected a TOML test fixture with literal newline escapes. Installed the development client with scripts/install_dev.py and checked the shared-history marker and MCP preview using a disposable project. It still reports 0.3.0a4. The public Alpha 4 download predates these changes. The actual Picker ran F3 with native sign-in probes A/B/A and returned to the original selection with the parent environment unchanged. 44 launch plans per pass were valid. No provider prompt or MCP process was started. The [shutdown diagnostics Windows build](https://github.com/pranavshantagiri/CDESK/actions/runs/51317281493) passed before these Phase 1 edits.

## 2026-12-23 / Published URL and latest gateway regression

The [direct and upgrade jobs](https://github.com/pranavshantagiri/CDESK/actions/runs/51262128542) passed. Scoop installed the 16.2 MB ZIP from the exact README URL, checked its hash and reported 0.3.0-alpha.4 as current on update. A separate clean runner upgraded Alpha 3 to Alpha 4. Both verified the installed shim, saved skin file, UI, versioned path and junction, shell resize, reconnect and stop. The [release tag build](https://github.com/pranavshantagiri/CDESK/actions/runs/51261734801) passed. The [post-release branch check](https://github.com/pranavshantagiri/CDESK/actions/runs/51262053456) also passed both jobs including workstation, recording, isolation, packaging and a clean extraction. Repeated scripts/check_gateway.py against a local OpenCode fixture for both aliases. No live model was requested. Required gateway settings and model IDs remain outstanding. The second Claude profile was signed out and no project trust was confirmed.

## 2026-12-22 / Provider directory and installed development build

**Development only.** Alt+P browses OpenCode providers on request and manages named models. The editor accepts FreeLLMAPI, Neon AI Gateway and other OpenAI-compatible endpoints. A saved entry references an environment variable. Home does no provider discovery on startup. Project filtering now counts duplicate names in one pass.

**Evidence.** All 129 Python tests passed locally in 101.592 seconds, including [provider tests](../clients/textual/tests/test_gateways.py). Reinstalled with `scripts/install_dev.py`. From outside the checkout the launcher reported 0.3.0a2, the unchanged preview version. The installed client opened the panels and Neon form in a headless test with synthetic state and found the bundled daemon.

**Integration.** Run `.venv\Scripts\python scripts/check_gateway.py` on Windows with OpenCode installed. OpenCode 1.18.18 sent the expected model and dummy bearer header to a loopback fixture and rendered a streamed reply. No authenticated service was tested. [Hosted checks](https://github.com/pranavshantagiri/CDESK/issues/7) remain open.

## 2026-12-22 / Compact Home

Replaced the oversized illustrations with a small mark above search and one project row. Details start closed. Alt+H controls the top row or tab strip, Alt+I toggles Home details and F10 controls the workstation sidebar. All 21 targeted Textual tests passed across skins, project selection, picker and workstation. The [previews](../README.md) use synthetic histories. Windows Terminal appearance still needs user review. [Decision](adr/0018-compact-home.md)

## 2026-12-22 / Launch from any folder

Verified the development archive checksum, extracted it outside the checkout and ran the installed UI smoke test. A per-user launcher in an existing PATH directory resolved in PowerShell and Command Prompt from the Windows home folder. Starting `cdesk` in a new Terminal tab launched the installed executable. [Setup instructions](../README.md#install-on-windows-x64) cover manual installation. This local installation does not automatically follow branch updates.

## 2026-12-22 / Screenshot review

Recorded the [screenshot review and provider request](adr/0018-compact-home.md) before implementation. The compact layout supersedes the illustrated button design.

## 2026-12-22 / Embedded agent review

**Native Claude and terminal startup.** [Windows build and portable verification](https://github.com/pranavshantagiri/CDESK/actions/runs/51011734300) passed at 00a604b. A subsequent live reconnect check found that a mount handler could yield before Textual marked the pane ready. The reader then exited early, leaving the pane connecting. Deferred reader startup to the next widget callback. The observer now advances through 64 KiB reads and preserves a bounded overlap for split labels. A delayed-mount test and a split-frame test cover both fixes.

[Native Claude Alt+M check](../scripts/check_agent_menu.py) opened a real client in a temporary empty profile with the Sonnet launch option. Verified onboarding, detach and retained process state. [Reconnect check](../scripts/check_claude.py) verified two independent viewer redraws, reconnect inside F8 and resize. Repeated the new-tab check against the installed uv package and bundled daemon after replacing its terminal view module with the reviewed fix. No sign-in, trust acceptance or inference. These final fixes were tested locally after the hosted run. All 123 Python tests passed in 113.081 seconds.

**Documentation and local verification.** Reworked the public overview and moved detailed workflows to the [user guide](GUIDE.md). The local suite passed all 121 tests in 121.566 seconds. Reinstalled through uv and checked the command, model menu module, daemon and selected Tokyo skin from outside the repository. No signed-in inference was performed.

**Tokyo and themed backgrounds.** Tokyo uses black with neon cyan, pink, gold and violet. Backdrops blend foreground ink with each skin's background. Checked rendered output at 84, 112 and 150 columns and corrected overflow that hid button labels. [Preview generator](../scripts/preview_home.py) renders synthetic projects for the README. [Daily integration](../scripts/check_daily.py) covers the selector and the portable smoke test now opens its Claude model page.

**Alt+M on the development branch.** Four selector tests passed. [Daily integration](../scripts/check_daily.py) ran two real Windows terminal hosts with offline Python stand-ins. The second profile received the Sonnet argument, the first received Opus and both tabs remained open when switching back. A separate test verified insertion without Enter. Neither test authenticates a client or verifies model access.

Recorded [the selector and scene requirements](adr/0017-agent-switcher.md). [GitHub milestone 1](https://github.com/pranavshantagiri/CDESK/milestone/1) tracks installer delivery separately from the engineering checkpoint cadence. Implementation is tracked by #15, with #10 and #14 open for validation.

## 2026-12-22 / Distribution and visual review

**Installation and updates.** The 113-test run and portable startup and reconnect checks passed before the final distribution changes. The PowerShell updater prototype was abandoned after files disappeared and Windows denied launcher restoration. No security settings were changed. The replacement uses uv for development and a Scoop manifest for the published ZIP. Confirmed the installed uv executable, version, daemon and a running Home from outside the checkout. The final targeted run passed ten tests covering distribution, skins and persistent launch. Real GitHub metadata confirmed the preview asset digest and absence of a stable release. Stable eligibility, missing checksums and downgrade rejection were tested with fixtures. Scoop is unavailable on this machine. A live stable upgrade remains open.

**Visual review.** The first rendered Forest screenshot exposed a cached Tokyo Night icon color. Per-theme glyphs now refresh the label cache. Four skin tests passed again, including a check for the stale ink. [Forest preview](forest.svg) uses a synthetic path and no conversations.

**Appearance on the development branch.** Four skin tests passed, including resize, saved color preferences, scene uniqueness and 32 accent-to-surface comparisons. Checked the rendered 84x30 Home with a synthetic empty profile. [Survey and decisions](adr/0016-release-and-design.md).

Captured installation, update and theme feedback in [ADR 0016](adr/0016-release-and-design.md) before implementation.

## 2026-12-22 / Project selection

**Development branch.** Alt+1 opens a local folder, Alt+2 recalls projects and Alt+3 opens GitHub. Checked 96x30 and 52x18 layouts. [Regression tests](../clients/textual/tests/test_projects.py) cover cancellation, local navigation without GitHub, bounded recents, malformed repository names and collision handling. A live GitHub CLI list found the public CDESK repository. A disposable clone to a path containing a space had both Git metadata and a README. No private repository was cloned. All 111 Python tests passed locally in 78.937 seconds. The rebuilt Windows ZIP passed local portable startup and shell reconnect checks. The new buttons were exercised in the source UI. This build is unreleased.

Recorded the [front-page choices](adr/0015-project-entry.md) before implementation. Local folders and GitHub repositories are the next priority.

## 2026-12-22 / Public access and fresh launch

Verified anonymous access to the public GitHub repository. The default branch remains main. Development builds and release downloads remain distinct. Reviewed common secret patterns in pushed history, issue content, release notes and five hosted logs. This was a limited pattern check.

On the development branch, Ctrl+N now opens Models if Claude is unavailable. Previously the picker could exit before reporting a missing launcher. Twelve picker, account and control tests passed locally, including an empty profile fixture and returning from Models with Esc. No live sign-in was needed.

## 2026-12-22 / Hands-on review

**Redesign verification.** All 107 Python tests passed locally in 89.076 seconds. Local packaging, portable smoke and reconnect, two synthetic daily profiles and three disposable Git worktrees passed. Installed Codex and OpenCode help confirmed the history flags without reading account data. [Windows build and clean runner verification](https://github.com/pranavshantagiri/CDESK/actions/runs/50872593397) passed at 9190c9b. Launched the local build in a separate tab without NO_COLOR. Final visual approval, signed-in handoff and live provider results remain open. No release was published.

**Home and sources on the development branch.** Grouped recent Claude chats by folder and added an empty start screen, model labels, project filtering, native Codex history and optional OpenCode discovery. Tested fixture views at 56, 86 and 128 columns and clicked the Accounts shortcut. Initial tests assumed direct F3 profile selection and an ungrouped list. Updated both navigation paths. Account and provider checks use fixtures, with live handoff still pending.

**Workstation and skins.** Fourteen terminal tests passed. A disposable real Windows shell at 72x24 survived cancel and was removed after confirmation. The skin preview passed a 38x14 simulated monochrome test. No existing hosts were stopped.

Recorded the two screenshot findings and user requirements before implementation. No release changes.

## 2026-12-21 / Phase 5 / Flight Recorder

**Hosted Windows verification.** [Build and verify](https://github.com/pranavshantagiri/CDESK/actions/runs/50862171453) both passed at `c79d9ec`. The build replayed the shell fixture. A separate runner verified the checksum, extracted to a path with spaces and exercised the packaged UI, recorder hook and shell reconnect with developer tools excluded from PATH. This leaves manual desktop testing and authenticated hooks open. GitHub flagged Node 20 action dependencies for maintenance.

**Local Windows build verification.** All 98 Python tests passed in 102.858 seconds. Built the development ZIP with `scripts/package_alpha.ps1` and checked it with `scripts/verify_portable.py`. Opening Ctrl+T left storage absent. The packaged executable accepted synthetic hook input in an isolated home. Shell launch and reconnect passed. Windows CI now runs [the shell reconstruction check](../scripts/check_recording.py). This was a local build, with [live agent testing](https://github.com/pranavshantagiri/CDESK/issues/13) still pending.

**Foreground workflow on the development branch.** [Ctrl+T](FLIGHT_RECORDER.md) starts an optional recording. F6 cycles through failed tools and unsuccessful launches or exits. The picker tests cover opening without creating a database, model and shell selection, navigation, export and confirmed deletion. A real Windows shell in a disposable repository produced nine events including a clean-to-dirty transition and exit 7. Tool and usage events were supplied by a fixture. A separate synthetic Claude hook exercised PowerShell and excluded the supplied path. Live agent validation remains open.

**Local event storage.** Five tests covered concurrent writes, bounded retention, JSON export, independent deletion, rejected hook input and a disabled hook that creates no files. Recorded tool details use categories and outcomes. The database holds up to 100 sessions and 1,000 events per session. Manual exports are separate.

**Measurement layer on the development branch.** Four tests verified process counters, invalid process IDs, missing Git and a disposable repository with unchanged index bytes. Three runs of 1,000 local Windows process reads took 15.97, 23.37 and 19.86 ms. This measures the counter calls alone. Git snapshots discard paths and reject oversized results. [Decision](adr/0013-flight-recorder.md)

## 2026-12-18 · Optimization checkpoint 2 · Phases 3 and 4

**Engineering checks passed.** The renderer rebuilt unchanged rows, each hidden tab held a viewer process and several Git actions looked up the same checkout twice. We now reuse unchanged rows, release hidden viewers after eight seconds and combine Git identity queries. The shell keeps running when a viewer closes.

| Measurement | Before | After |
|---|---:|---:|
| Single changed row, median of 101 draws | 6.81 ms | 0.70 ms |
| Full redraw, same fixture | 6.49 ms | 4.46 ms |
| Four tabs with one visible, idle bridge working set | 20.23 MiB | 5.07 MiB |
| List 20 worktrees, median of five runs | 404 ms | 284 ms |
| Inspect one of 20 worktrees, median of five runs | 1,897 ms | 1,044 ms |
| Git processes per inspection | 10 | 7 |

Returning to a suspended tab can add bridge startup time. The memory row counts viewer processes only. The comparison used Windows shells and a headless UI. A matched OpenCode benchmark is still open in [#5](https://github.com/pranavshantagiri/CDESK/issues/5).

[Reproduction steps and ranges](PERFORMANCE.md#checkpoint-2-phases-3-and-4) · [Git changes](https://github.com/pranavshantagiri/CDESK/commit/7706d93f400b29e45310a6d6a78d458c9f5b0c47) · [Renderer changes](https://github.com/pranavshantagiri/CDESK/commit/869d346e42951b80d737eb3a1a104a6462ab06e5)

### Stability and packaging

- **30-minute stress test** · Four shells completed 15,547 resize and reconnect cycles with 192,168,183 bytes of output, zero gaps, no crossed markers and no remaining hosts. The first attempt timed out across a clock jump. Only the complete retry counts. [Closed issue #11](https://github.com/pranavshantagiri/CDESK/issues/11)
- **Memory follow-up** · Across 60 samples, combined host working set fell from 25.86 to 24.28 MiB. Private memory rose from 5.38 to 6.11 MiB. A longer run is needed to tell whether it levels off. [Measurement scope](PERFORMANCE.md#extended-terminal-check)
- **Windows verification** · 76 Python and 16 Rust tests passed. The first hosted daily check failed during profile selection. Resolving the fixture home consistently fixed the rerun. A second runner checked the ZIP hash, extraction into a path with spaces, missing-client feedback, launch and reconnect with only System32 on PATH. [Passing workflow](https://github.com/pranavshantagiri/CDESK/actions/runs/50179975175) · [Fixture fix](https://github.com/pranavshantagiri/CDESK/commit/f6b5b166cb27006bea2d047c6aba77d75bd4806c)

## 2026-12-18 · Git isolation and workstation validation

**F11** opens worktrees from the picker or workstation. Three real Windows shells created independent changes in a disposable Git repository. Each change was reviewed, merged and cleaned up. Tests covered conflicts, changed branch tips, locked or dirty checkouts and active terminals. Cleanup retains branches. [Design and trade-offs](adr/0012-isolation.md) · [Integration test](https://github.com/pranavshantagiri/CDESK/blob/582159a/scripts/check_isolation.py)

**F12** toggles compact workstation status. The [daily test](https://github.com/pranavshantagiri/CDESK/blob/582159a/scripts/check_daily.py) switched between two synthetic profiles, resumed sessions in Unicode paths, exchanged replies through four fresh F8 views and verified the original transcripts were unchanged. The live check stopped at Claude’s workspace trust prompt. No trust decision was made.

**Ollama** generated replies from both small Qwen models on a disposable loopback server with cloud features disabled. Discovery excluded the embedding model, reported the stopped server and recovered after restart on retry. The machine stayed connected to the network. [Local inference test](https://github.com/pranavshantagiri/CDESK/blob/582159a/scripts/check_ollama.py)

## 2026-12-17 · Optimization checkpoint 1 · Phases 1 and 2

The picker now ranks directory entries before checking individual files and runs idle refreshes off the UI thread. A manual refresh or account change invalidates an older scan. Quiet host lists refresh less frequently, and Git preview reads are bounded.

| Measurement | Before | After |
|---|---:|---:|
| Warm refresh of 1,000 synthetic sessions, two run medians | 58.17–69.82 ms | 41.64–41.84 ms |
| Peak traced Python allocation during refresh | 1,048–1,078 KiB | 215 KiB |
| Host list launches over 15 quiet timer ticks | 15 | 5 visible, 0 hidden |

A later picker run during the terminal stress test took 131 ms with the same 215 KiB allocation. Repeat on an idle machine before attributing the timing change to code. [Benchmark method](PERFORMANCE.md#checkpoint-1-phases-1-and-2) · [Background work decision](adr/0011-background-work.md)

## 2026-12-17 · First Windows prereleases

- [Early Alpha](https://github.com/pranavshantagiri/CDESK/releases/tag/v0.3.0-alpha.1) packaged the Rust host, CLI and terminal UI. F1 launches installed Claude Code, Codex, OpenCode and Ollama clients. Model weights and credentials stay outside the ZIP.
- [Early Alpha 2](https://github.com/pranavshantagiri/CDESK/releases/tag/v0.3.0-alpha.2) added F1 then F5 to discover installed Ollama chat models on demand. [Model guide](MODELS.md) · [Discovery commit](https://github.com/pranavshantagiri/CDESK/commit/d9a425707a05fd096ea609883d8f070d13cc46a4)

## 2026-12-13 to 2026-12-15 · Foundation and first workstation

| Date | Milestone | Evidence |
|---|---|---|
| Dec 13 | Configuration checks, Windows setup and a searchable session picker | [CLI](https://github.com/pranavshantagiri/CDESK/commit/edf032f4d82620b9592aecb87fd69ad6d530c986) · [Picker](https://github.com/pranavshantagiri/CDESK/commit/2264c1895ab943d7a7645fb27f648aba722b0928) |
| Dec 13 | F2 skin preview, F3 profile switching, F4 local extension browsing and F6 message search | [Skins](adr/0003-picker-skins.md) · [Accounts](adr/0004-account-switching.md) · [Library](https://github.com/pranavshantagiri/CDESK/commit/ff3def7df384b4a8ce5b446f0f393d1953311352) · [Search](https://github.com/pranavshantagiri/CDESK/commit/b521a4147d7c8535714f3fb4690dc60c011b702f) |
| Dec 13 | Rust ConPTY hosts, bounded output, owner-restricted pipes and F7 reconnect | [Host design](adr/0006-local-hosts.md) · [Reconnect check](https://github.com/pranavshantagiri/CDESK/commit/24bb0dbaa80fd0d03d0b56b4702f1449570845a0) |
| Dec 13 | F8 embedded terminals, tabs, split panes, command palette and shortcut overrides | [Workstation](adr/0007-workstation.md) · [Integration](https://github.com/pranavshantagiri/CDESK/commit/6364f56479d1aca041ff2893bc29249d8df120f9) |
| Dec 14 | F9 Agent Studio controls, budget status and worker receipts | [Studio](adr/0008-studio-control.md) |
| Dec 15 | Ctrl+G staged and unstaged diff review with split and unified layouts | [Workspace review](adr/0009-workspace-review.md) |

## Open validation at the December 18 checkpoint

| Priority | Work remaining | Tracking |
|---|---|---|
| High | Switch two signed-in accounts, resume in the original folder and reconnect to an authenticated conversation | [#1](https://github.com/pranavshantagiri/CDESK/issues/1) · [#2](https://github.com/pranavshantagiri/CDESK/issues/2) · [#3](https://github.com/pranavshantagiri/CDESK/issues/3) |
| High | Repeat inference without external networking and install on a Windows desktop without developer tools | [#4](https://github.com/pranavshantagiri/CDESK/issues/4) · [#10](https://github.com/pranavshantagiri/CDESK/issues/10) |
| Follow-up | Compare OpenCode under matched workloads, measure whole-system model memory and test hosted failures | [#5](https://github.com/pranavshantagiri/CDESK/issues/5) · [#6](https://github.com/pranavshantagiri/CDESK/issues/6) · [#7](https://github.com/pranavshantagiri/CDESK/issues/7) |
| Follow-up | Confirm live Studio orders, review extension permissions and validate large interactive Git reviews | [#8](https://github.com/pranavshantagiri/CDESK/issues/8) · [#9](https://github.com/pranavshantagiri/CDESK/issues/9) · [#12](https://github.com/pranavshantagiri/CDESK/issues/12) |

## How to extend this log

Update the current position and add a dated entry above the previous milestones. Group related commits. Record the user-visible change, why it was needed, what ran, what passed or failed, and what remains. Link the relevant test, issue, decision or release. For each optimization checkpoint, include the phase pair, workload, baseline, result, units and trade-offs. Keep earlier measurements intact when adding later results.
