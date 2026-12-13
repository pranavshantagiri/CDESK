# CDESK roadmap

## 0.0.1 / Engineering foundation

- [x] 0.1 Capture the scope and decisions
  - [x] Preserve the specification and P01–P12
  - [x] Record the runtime boundary in ADR 0001
- [ ] 0.2 Build a local CLI (P01, P04)
  - [ ] Validate workspace roots from TOML
  - [ ] Cover missing paths and malformed files
- [ ] 0.3 Make setup reproducible (P08)
  - [ ] Package the Python client separately
  - [ ] Run checks on Windows and launch from a clean clone

## 0.1.0 / Workspace intelligence

- [ ] 1.1 Discover Claude profiles and resolve shim paths with fixtures
- [ ] 1.2 Index JSONL read-only and verify original file hashes (P03)
- [ ] 1.3 Search and refresh the Textual view
- [ ] 1.4 Resume a selected session in its original workspace

See [the full phase gates](docs/PROJECT_SPEC.md#07--development-phases) for phases 2–10 covering persistence, workstation UI, Git isolation, observability, session graphs, adapters, orchestration, hardening and release.
