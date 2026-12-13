# CDESK roadmap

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
    - [ ] Verify two live signed-in accounts remain usable after switching back
- [x] 1.2 Index recent JSONL summaries in memory and verify original file hashes (P03)
- [ ] 1.3 Search and refresh the Textual view
  - [x] Refresh idle results without changing an active search or selection
  - [ ] Search conversation text beyond the opening prompt
  - [x] Optional Skins page with keyboard preview and local preferences
- [ ] 1.4 Resume a selected session in its original workspace
  - [x] Verify arguments and working directory with a Windows batch fixture
  - [ ] Confirm a live Claude Code handoff

See [the full phase gates](docs/PROJECT_SPEC.md#07--development-phases) for phases 2–10 covering persistence, workstation UI, Git isolation, observability, session graphs, adapters, orchestration, hardening and release.
