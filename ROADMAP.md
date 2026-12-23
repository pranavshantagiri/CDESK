# CDESK roadmap

## Priority 0 / Before Phase 6

Current focus is Phase 1 account switching and original-folder resume. Keep the other phase gates open until their live checks pass.

[Hands-on design requirements and decisions](docs/adr/0014-home.md) take precedence over milestone expansion.

- [x] Compact the project header and hide optional panels.
- [x] Add an on-demand OpenCode directory and saved provider editor.
- [x] Exercise both preset aliases with OpenCode and a loopback fixture. Cover denied requests and unavailable providers in tests.
- [ ] Verify authenticated FreeLLMAPI, Neon and hosted error handling ([#7](https://github.com/pranavshantagiri/CDESK/issues/7)). [Design review](docs/adr/0018-compact-home.md)
- [x] Open embedded agent tabs from a bottom profile and model selector. Verify native Claude onboarding and reconnect in a temporary profile.
- [x] Add four selectable Home scenes, brief menu fades and a master motion switch. [Motion decision](docs/adr/0023-motion.md)
- [x] Add black neon Tokyo and compact palette marks. The large scenery was retired in the compact Home review.
- [x] Document Scoop, portable and uv installs. Generate a checksum-pinned manifest for stable updates.
- [x] Publish [Early Alpha 3](https://github.com/pranavshantagiri/CDESK/releases/tag/v0.3.0-alpha.3) and refresh its Scoop manifest.
- [x] Separate pre-send failures from missing replies and preserve earlier test errors.
- [ ] Resolve intermittent local portable shutdown failures ([#10](https://github.com/pranavshantagiri/CDESK/issues/10)).
- [x] Validate the physical Scoop install path and preference retention.
- [x] Publish Early Alpha 4 after verifying the corrected junction path in the clean portable Windows job.
- [x] [Confirm the Alpha 3 to Alpha 4 Scoop upgrade](https://github.com/pranavshantagiri/CDESK/actions/runs/51261824987) on a fresh Windows runner with a staged manifest.
- [x] [Install the public manifest URL and check updates](https://github.com/pranavshantagiri/CDESK/actions/runs/51262128542) on a separate clean runner.
- [ ] Check the first real stable release ([GitHub milestone 1](https://github.com/pranavshantagiri/CDESK/milestone/1)).
- [x] Give each skin its own accents and replace the earlier illustrated buttons with the [compact Home](docs/adr/0018-compact-home.md).
- [x] Put three compact choices first on Home. Open a folder, return to a project or choose a GitHub repository. See [ADR 0015](docs/adr/0015-project-entry.md).
- [x] Offer model selection for New on machines without a Claude launcher
- [x] Project home, provider directory and on-demand Codex and OpenCode history
- [x] Check installed Claude Code, Codex and OpenCode versions and sign-in status. Add optional Home motion.
- [ ] Validate signed-in handoffs. ChatGPT web and Agnes remain external.
- [x] Responsive color, skins, sorted keys and primary actions without F11
- [x] Confirmed terminal close and [packaged Windows checks](https://github.com/pranavshantagiri/CDESK/actions/runs/50872593397)

See the [dated progress log](docs/PROGRESS.md) for milestone results, release history and remaining validation.

## Optimization checkpoints

- [x] Phases 1 and 2 retrospective [performance pass](docs/PERFORMANCE.md). Live validation remains tracked separately.
- [x] [Phase 3 and 4 engineering checkpoint](docs/PERFORMANCE.md). A one-row redraw fell from 6.8 ms to 0.7 ms. Four-tab idle bridge working set fell from 20.2 MiB to 5.1 MiB. Three-worker isolation passed with real shells. Live authentication and the standalone OpenCode comparison remain open.
- [ ] Repeat after phases 5 and 6, before phase 7. Recheck this checkpoint if live validation requires architectural changes.
- [ ] Remaining phase 3 live validation alongside user-requested phase 4. Prioritize [signed-in handoff, offline models, clean installs and terminal stability](https://github.com/pranavshantagiri/CDESK/issues?q=is%3Aopen+label%3Apriority%3Ahigh) before adding new provider management.


## 0.0.1 / Engineering foundation

- [x] 0.1 Capture the scope and decisions
  - [x] Preserve the specification and P01–P12
  - [x] Record the runtime boundary in ADR 0001
- [x] 0.2 Build a local CLI (P01, P04)
  - [x] Validate workspace roots from TOML
  - [x] Cover missing paths and malformed files
- [x] 0.3 Make setup reproducible (P08)
  - [x] Package the Python client separately
  - [x] Run checks on Windows and launch from a clean clone

## 0.1.0 / Workspace intelligence

- [x] Show recent sessions from the active Claude profile
- [x] Filter by folder or opening prompt and refresh manually
- [x] Verify the resume command with a simulated launcher
- [x] 1.1 Resolve the active profile from simple Windows launchers with fixtures
  - [ ] Highlight feature — switch existing Claude profiles without signing out
    - [x] Scope results to the selected folder and label shared histories
    - [x] Launch new and resumed chats with process-local configuration
    - [x] Check a highlighted profile's sign-in status on demand
    - [x] Retain checked sign-in results by profile and flag shared history across Home, Accounts and the agent selector.
    - [ ] Verify two live signed-in accounts remain usable after switching back
- [x] Inspect local project MCP declarations on demand in F4 without executing servers.
- [x] 1.2 Index recent JSONL summaries in memory and verify original file hashes (P03)
- [x] 1.3 Search and refresh the Textual view
  - [x] Refresh idle results without changing an active search or selection
  - [x] Search conversation text beyond the opening prompt
  - [x] Optional Skins page with keyboard preview and local preferences
- [ ] 1.4 Resume a selected session in its original workspace
  - [x] Verify arguments and working directory with a Windows batch fixture
  - [x] Keep the picker open when a selected folder is missing. Recheck before launching.
  - [ ] Confirm a live Claude Code handoff

## 0.2.0 / Persistent runtime (reconnect gate passed on Windows)

- [x] 2.1 Host a Windows shell with ConPTY, resize it and verify bidirectional I/O
- [x] 2.2 Retain bounded output while no in-process viewer is attached
- [x] 2.3 Move supervision into cdeskd with owner-restricted local IPC v1
- [x] 2.4 Verify persistent sessions across agents
  - [x] Detach with Ctrl+] and reconnect from another Windows client process
  - [x] Run two shells with distinct profile environments and independent I/O
  - [x] Add F7 for optional persistent launch, reconnect and finished-session cleanup
  - [x] Start native Claude from F7, detach and reconnect to its welcome screen in a temporary profile
  - [x] Verify the signed-in workspace trust prompt redraws on resize without accepting it
  - [x] Reopen CDESK, select the existing Claude host through F7 and confirm a fresh redraw

Further live checks with a trusted workspace and signed-in conversation remain under 1.4.

## 0.3.0 / Agent workstation

- [x] Inspect the current workspace diff on demand with split and unified layouts

- [x] 3.1 Embed interactive terminal views with live state and resize
- [x] 3.2 Add a sidebar, multiple tabs, split panes and an active terminal status line
- [x] 3.3 Launch ordinary shells and Claude without leaving the workstation
- [x] 3.4 Expose the workstation in the command palette and support shortcut overrides
- [x] Toggle F8 status details while keeping terminal focus
- [ ] 3.5 Validate a daily workflow, including signed-in use in a trusted workspace
  - [x] Verify two real Windows shells receive input independently in split panes
  - [x] Reopen a native F7 Claude process inside an F8 pane and verify live redraw
  - [x] Reopen two synthetic profiles in separate Unicode paths through F7 and F8 with unchanged transcripts
  - [x] Run four isolated shells for 30 minutes and verify real split redraw, reconnect and finished-host cleanup
  - [x] Verify portable build on a fresh hosted Windows runner with System32-only PATH
  - [ ] Validate an authenticated conversation in a workspace the user has trusted

## Phase 4 / Git isolation

- [x] Detect a trusted main checkout on demand and create independent linked worktrees
- [x] Persist agent, branch and checkout ownership using Git metadata
- [x] Review changes, detect committed conflicts and confirm integrations explicitly
- [x] Reject unsafe cleanup and retain branches
- [x] Validate three concurrent shell workers editing, committing and integrating separate files with `scripts/check_isolation.py`
- [ ] Repeat with live provider agents after authenticated workflow checks

## Phase 5 / Flight Recorder

- [x] Capture bounded Git state and sample a Windows process without spawning a helper
- [x] Store structured events locally and accept explicit agent hooks
- [x] Record foreground runs and inspect the timeline, reported usage and context
- [x] Export and delete recordings and reconstruct a completed shell session
- [ ] Verify tool outcomes from a live agent in a trusted project against the [timeline](docs/FLIGHT_RECORDER.md) ([#13](https://github.com/pranavshantagiri/CDESK/issues/13))

## Early Alpha model integration

- [x] Start installed model clients in persistent terminal tabs on demand (ADR 0010)
- [x] Discover local Ollama chat models on demand. [Early Alpha testing](https://github.com/pranavshantagiri/CDESK/issues?q=is%3Aissue+label%3Atesting)
- [ ] Compare total idle CPU and memory against standalone clients for identical projects
- [ ] Add provider discovery and cross-client session management after validation

## Research-led delivery after the current gate

[Master plan](docs/PROJECT_SPEC.md#07--development-phases) · [Tool research](docs/TOOL_RESEARCH.md) · [Agent research](docs/AGENT_RESEARCH.md) · [Decision](docs/adr/0021-research.md)

Every item starts with a review of upstream architecture and a disposable comparison. Test the missing-tool path, document the result and revise the choice before building. All items below are pending.

### Phase 6 / Session graph and search

- [ ] 6.1 Extend Ctrl+P with project-scoped file names and literal line hits. Compare rg JSON, Git enumeration and ignore walkers. Test Unicode, exclusions, no matches, cancellation and 10k files.
- [ ] 6.2 Persist parent and child references, annotations and Git revisions. Test independent branches, missing sessions, stale lines and unsupported forks without rewriting originals.
- [ ] 6.3 Compare independent approaches in a keyboard-accessible graph. Verify a clean restart and unchanged source histories.
- [ ] Measure phases 5 and 6 before 7.

### Phase 7 / Adapters, context and handoff

- [ ] MCP discovery through supported clients. Verify server identity and transport, authorization, tools, resources and prompts. Test list changes and pagination.
- [ ] 7.1 Publish capability contracts and probe two distinct concurrent clients. Separate native resume from explicit handoff.
- [ ] 7.2 Preview a bounded context map by query or diff. Benchmark existing packers and symbol rankings. Test secrets, links, generated files, binary content, schema samples and logs.
- [ ] 7.3 Transfer an editable task brief between two accounts or providers with consent. Verify cancellation sends nothing and the original tab survives.

### Phase 8 / Orchestration and approvals

- [ ] MCP operations. Review schemas before tool calls, resource reads and prompt retrieval. Require confirmation for external effects. Test timeouts, cancellation, revocation and redacted evidence.
- [ ] 8.1 Add optional queues, dependencies, budgets and notifications. Validate stale approvals and disconnects with simulated migrations and shell changes.
- [ ] 8.2 Integrate hunk staging, diff inspection and PR review or checkout around existing worktrees. Require explicit action for writes.
- [ ] 8.3 Evaluate deterministic parsers, AST transformations, formatters and conversions with golden fixtures. Track CPU, RAM, GPU, token and cost data with source labels.
- [ ] Measure phases 7 and 8 before 9.

### Phases 9 and 10 / Production and stable release

- [ ] 9.1 Audit IPC, recovery, credentials, migrations and Windows and Linux behavior. Compare optimized Textual and targeted Rust alternatives on matching workloads.
- [ ] 10.1 Test install, upgrade, rollback and uninstall with an unfamiliar user. Stabilize the protocol, SDK and configuration.
- [ ] Measure phases 9 and 10 before 11.

### Phases 11 and 12 / Opt-in integrations

- [ ] 11.1 Test container logs, service lifecycle, disk inspection, cleanup previews and temporary tunnels. Verify cancellation and explicit external exposure.
- [ ] 11.2 Add API requests, streaming filters, schema checks and optional offline search, log analysis and shell suggestions. Benchmark against literal search and deterministic tools.
- [ ] Manage scoped MCP servers. Review add, enable, disable, reconnect and removal with rollback. Delegate login to each native client.
- [ ] 12.1 Test SSH reconnect, remote persistence and separate local and remote workspace identity under link loss.
- [ ] 12.2 Publish optional extension contracts for domain-specific APIs, hardware, dotfiles, secret managers, command examples and media controls. Validate permission boundaries, removal and offline startup.
- [ ] Measure phases 11 and 12 before expanding scope.

## Optional Agent Studio control

- [x] Watch studio workers and append pause, resume, stop and redirect orders with F9 (ADR 0008)
- [ ] Confirm orders against a live studio run

## Optional extension library

- [x] Browse personal skills, installed plugin names and cached Claude marketplaces
- [x] Preview extension sources and declared components from local catalogs
- [ ] Review actual permissions before adding installation support

See [the full phase gates](docs/PROJECT_SPEC.md#07--development-phases).
