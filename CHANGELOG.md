# Unreleased

- Keep the current search available when a resume folder is gone. Stop pending Home frames during teardown.

- Add quiet snowfall, fireflies, sparks and rain in Home whitespace. F2 A chooses a scene. F2 M also controls menu fades and the mark.

- Search project MCP server declarations in F4 for Claude, Codex and OpenCode without starting a server.

- Show shared Claude history in Home and the agent selector. Compare per-profile sign-in checks in the account dialog.

- Show pending terminal shutdown, distinguish transport failures and retain the first failing verification operation.

- Extend the master plan and roadmap with research and reuse decisions for search, handoff, approvals and optional tools. Preserve the original session graph and stable release gates.

- Verified the documented Scoop URL on a fresh runner separately from the staged upgrade test.

- Retry Windows verification folder cleanup after short file locks. The hosted Alpha 3 to Alpha 4 Scoop upgrade passed.

- Pin the published Early Alpha 4 checksum and exercise Scoop upgrade through both directory paths.

# 0.3.0-alpha.4 / Early Alpha 4

- Compare both daemon paths through the same Windows process API when Scoop launches a shell through its current directory junction. Allow slow cold starts. Test shell access across both path forms.

- Pin the published Early Alpha 3 ZIP in Scoop and add an isolated Windows upgrade workflow.

# 0.3.0-alpha.3 / Early Alpha 3

- Check the portable client version and provider setup on an isolated profile. Permit explicit preview manifest upgrades and refuse downgrades.

- Add an explicit one-request provider check and run both saved gateway presets against a local streaming fixture.

- Add a brief Home accent with a motion switch in Skins and respect reduced Textual animations.

- Add Alt+P for on-demand OpenCode discovery and saved FreeLLMAPI, Neon AI Gateway or custom OpenAI-compatible endpoints.

- Fold project navigation after selection, make Home details optional and toggle the top row with Alt+H. Replace the large scenery with a tiny palette mark.

- Fix an intermittent embedded terminal stuck on connecting when its mount handler yielded before the reader started. Verify native Claude launch and reconnect in a temporary profile.

- Separate the public quick start from the full Windows guide and illustrate the embedded profile picker with synthetic data.

- Reworked Tokyo Night Storm with a black canvas and neon inks.

- Choose a profile and model from Alt+M on Home or in F8, launch an embedded tab or switch to one already open.

- Added a Scoop manifest for the published preview, stable-release manifest refresh and a uv installer that bundles the Windows daemon.

- Refresh icon colors when changing skins and the compact path after changing folders.

- Illustrated Home with Pip, four original scenes, multicolor palettes and compact project controls.

- Documented and verified a per-user Windows launcher for typing `cdesk` from any project folder.

- Choose a folder, recent project or GitHub repository from three large Home buttons. Confirm a new destination before cloning.

- Keep the picker open and offer Models when Ctrl+N is pressed without a Claude launcher.

- Verified the redesigned picker and terminal workflows on [hosted Windows](https://github.com/pranavshantagiri/CDESK/actions/runs/50872593397).

- Group recent Claude chats by project. Browse other clients in F3, Codex history with Alt+C and OpenCode with Alt+O.

- Confirm terminal shutdown with Ctrl+Delete then Y in F7 or F8. Worktrees move to Ctrl+O. F2 can override monochrome with C.

- Added portable recorder hook support and Windows regression checks for shell reconstruction and packaged hook delivery. [Both Windows jobs passed](https://github.com/pranavshantagiri/CDESK/actions/runs/50862171453).

- Press Ctrl+T to record a foreground model or shell. Review usage, jump to failures with F6 and export or delete the timeline.

- Added a bounded SQLite event log, structured hook input and manual JSON exports.

- Added optional Windows process measurements and bounded Git summaries for the Flight Recorder.

- Added a [project progress log](docs/PROGRESS.md) covering releases, phase results, optimization checkpoints and open validation.

- Verify the portable archive checksum and missing-client feedback. Test pane recovery after idle bridge shutdown and cleanup of finished shells.

- Reuse unchanged terminal rows and release hidden-tab bridge processes after eight seconds. Persistent terminals continue running.
- Avoid redundant Git queries during worktree discovery and inspection.
- Validate local models with a separate cloud-disabled Ollama server and add a fresh-runner portable Windows check.

- Create isolated agent worktrees with F11, inspect changes and merge or remove them after confirmation. Launch terminals in the selected worktree without changing the parent directory.

- Exercise F3 profile switching, session resume and four F8 reconnects with offline test identities.

- Toggle a compact F8 status line with F12 without losing keyboard focus.

- Apply the same authentication override checks during explicit profile launch and sign-in checks.
- Exercise F8 model discovery with a local fixture in the portable build smoke test.

- Move idle history scans off the UI thread and reduce temporary allocations.
- Back off quiet F8 host checks and suspend them when the sidebar is hidden. F4 refreshes immediately.
- Bound Git preview reads to 1 MiB per command.

# 0.3.0-alpha.2 / Early Alpha

- Press F5 inside Models to find installed Ollama chat models without loading weights.

# 0.3.0-alpha.1 / Early Alpha

- Launch installed model clients from F1, including two small Ollama presets and custom provider IDs.
- Reuse Rust terminal buffers and avoid a large allocation on common pipe connections.
- Package the terminal UI, CLI and persistent host together for Windows x64.

- Review staged and unstaged Git changes for a highlighted project from Ctrl+G or the command palette.

- Studio screen (F9) shows estimated spend, per-worker cost, workers held for redirect, shell receipts with exit codes, budget status, and a red banner when a budget paused work.

- Watch Agent Studio workers with F9 and pause, resume, stop or redirect them. Open a department's host in F8.

- Extend the Claude smoke check to reopen the same native terminal in F8 and verify a live redraw.

- Find picker commands with Ctrl+P and optionally override shortcuts in a local TOML file.

- Add a workstation with a host sidebar, clickable tabs, split panes, focused input and independent shell or Claude launches.

- Render terminal output inside Textual, forward keys and paste, and pause hidden panes.

- Verify that a second CDESK picker reconnects to the same Claude host and receives fresh output after resizing.

- Reuse a Windows terminal client for repeated pane reads, input and resize requests.

- Check a profile's sign-in status with Ctrl+S inside Accounts without switching profiles.

- Preserve the launcher's process environment when creating ConPTY children. Verify F7 against the installed Claude welcome screen using an isolated profile.

- Launch persistent Claude sessions and reconnect from F7. Display program, profile and working directory. Clear finished terminals without stopping active ones.

- Run Windows terminals under independent cdeskd hosts and reconnect through versioned local named pipes.

- Inspect cached marketplace source and component declarations without loading plugin code.

- Search user and assistant messages on demand with F6 and resume a matching conversation.

- Added an experimental Rust terminal owner with ConPTY input, resize, exit status and bounded output across viewer disconnects.

- Browse local skills, plugins and marketplace catalogs under F4.

- Switch existing Claude profiles with F3, identify shared histories and start a chat with Ctrl+N. Alternate profiles use a child-only configuration directory.

- Defined no-logout account switching as a Phase 1 milestone.

- Refresh recent sessions every ten seconds while the search box is empty and focused.

- Press F2 to preview four picker skins and remember a choice locally.

- Reuse unchanged session summaries on refresh and drop missing files from memory.

- Follow simple Windows Claude launcher profile overrides and stop resume if the active profile changes.

- Added workspace path validation and a terminal report for Windows.
- Added a PowerShell setup script and Windows CI.
- Added a recent Claude session picker with keyboard search, refresh and native resume.
- Track byte offsets across scrollback eviction and verify simultaneous terminals with separate profile environments.
