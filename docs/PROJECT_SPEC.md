# CDESK — Project Master Plan

**A terminal-native runtime, workspace manager and observability platform for AI coding agents.**

CDESK gives humans and coding agents a shared terminal workspace. Typing `cdesk` must remain enough to start. Additional tools are optional. [Current gates](../ROADMAP.md) and [dated evidence](PROGRESS.md) track delivery.

---

# 01 — Project identity

| Property | Decision |
|---|---|
| Name | CDESK |
| Category | Developer infrastructure |
| Product type | Agent workstation and runtime |
| Distribution | Open source |
| Interface | Terminal-native |
| Primary platform | Windows 11 |
| Future platforms | Linux, macOS |
| Primary language | Rust |
| Initial interface | Python + Textual |
| First supported agent | Claude Code |
| Execution model | Local-first |
| Cloud dependency | None introduced by CDESK itself |
| Proposed licence | Apache 2.0 |

## The problem

AI coding agents are becoming increasingly capable, but their surrounding development environments are fragmented.

Developers have to manually manage terminals, conversations, branches, worktrees, context windows, permissions and concurrent agents.

Traditional terminal multiplexers understand processes but not AI agents. AI chat interfaces understand conversations but generally provide less control over the underlying development environment.

**CDESK should bridge those two layers.**

## The product vision

Imagine combining selected capabilities of tmux, Git worktrees, an IDE's workspace explorer, a process manager and an application observability platform into one terminal-native environment specifically designed for coding agents.

CDESK should not implement another LLM or attempt to replace Claude Code.

It should provide the infrastructure in which coding agents operate.

---

# 02 — Permanent engineering principles

These are the rules we refer to whenever we make an implementation decision.

| ID | Principle | Implication |
|---|---|---|
| P01 | Local-first | No mandatory CDESK servers or accounts |
| P02 | Agent independence | Claude is an adapter, not the foundation |
| P03 | Non-destructive | Never rewrite original agent conversation history |
| P04 | Terminal-native | No mandatory browser or Electron interface |
| P05 | Process persistence | Interface lifetime must be independent of agent lifetime |
| P06 | Explicit isolation | Concurrent agents must not accidentally overwrite each other's work |
| P07 | Observability | Important agent actions should be inspectable where supported |
| P08 | Extensibility | New agents and integrations should not require core rewrites |
| P09 | Performance | Minimal idle resource consumption and responsive navigation |
| P10 | User sovereignty | Users control permissions, execution and data |
| P11 | Honest telemetry | Never present inferred metrics as measured facts |
| P12 | Progressive complexity | Basic usage should remain simple despite advanced capabilities |

For example, if we later decide to introduce a cloud database for synchronising sessions, that decision would conflict with P01 unless it were an optional extension.

These principles should prevent feature creep from turning CDESK into an incoherent product.

---

# 03 — The final product

CDESK will consist of eight major subsystems.

## 3.1 — Workspace Manager

**Phase 1 highlight — switch Claude accounts without logging out.** Select an existing local profile, see only its conversations and start or resume Claude Code under that profile. Switching must leave other sign-ins, running processes and the default shell unchanged. Claude Code owns authentication. CDESK never copies credentials. Future persistent sessions must retain their launch profile across UI switches.

The organisational layer of CDESK.

| Feature | Target |
|---|---|
| Dynamic project discovery | Automatic |
| Multiple workspace roots | Supported |
| Project folders and grouping | Supported |
| Conversation search | Full-text |
| Session resumption | Native agent mechanisms |
| Project pinning | Supported |
| Recent workspaces | Supported |
| Workspace-specific preferences | Supported |
| Git repository discovery | Automatic |
| Account and configuration profiles | Supported |

Unlike the original implementation, a workspace will be a first-class CDESK object rather than merely a folder inside Claude's configuration directory.

A workspace could contain multiple repositories, agents, conversations and worktrees.

## 3.2 — Agent Runtime

The most important technical component.

Responsible for launching, hosting, monitoring and terminating agent processes.

It will support:

- Interactive terminal hosting using PTYs.
- Multiple simultaneously running agents.
- Background execution.
- Attaching and detaching from running sessions.
- Terminal resizing and input forwarding.
- Process health monitoring.
- Scrollback buffers.
- Graceful termination and crash handling.

The runtime will continue operating even if the CDESK interface closes.

## 3.3 — Terminal Multiplexer

A terminal management system designed around agent workflows.

Conceptual layout:

```text
┌────────────────────────────────────────────────────────────────────┐
│ CDESK / EVOLVE AI                         03 ACTIVE     LOCAL ●    │
├──────────────────┬─────────────────────────────────────────────────┤
│ WORKSPACES       │ CLAUDE 01 │ CODEX 01 │ TERMINAL                 │
│                  ├─────────────────────────────────────────────────┤
│ ▼ Evolve AI      │                                                 │
│   ● Frontend     │  Claude Code                                    │
│   ● Backend      │                                                 │
│   ○ Archive      │  Implementing the archive component...          │
│                  │                                                 │
│ ▶ NASA Flame     │  ✓ Read src/archive.js                          │
│ ▶ Selenium      │  ✓ Updated src/animation.js                      │
│ ▶ Purple Team   │                                                 │
│                  │  >                                              │
├──────────────────┼─────────────────────────────────────────────────┤
│ WORKTREES        │ ACTIVITY                                        │
│                  │                                                 │
│ main             │ 12:41  frontend   modified archive.js           │
│ agent/frontend   │ 12:42  backend    tests passed                   │
│ agent/backend    │ 12:43  frontend   awaiting input                │
├──────────────────┴─────────────────────────────────────────────────┤
│ git: frontend +3  │ context: 64% │ cost: $0.42 │ agents: 3         │
└────────────────────────────────────────────────────────────────────┘
```

The interface will be customisable, with Tokyo Night Storm as our initial default theme.

## 3.4 — Git Isolation Engine

Agents should be able to work concurrently without interfering with one another.

```text
Repository
    │
    ├── main
    │
    ├── worktree/frontend
    │       └── Claude Agent 01
    │
    ├── worktree/backend
    │       └── Claude Agent 02
    │
    └── worktree/testing
            └── Codex Agent 01
```

CDESK will manage worktree creation, branch assignment, diffs, commit history, conflict detection and user-controlled merging.

Git worktrees provide working-directory isolation, not security sandboxing. Actual security isolation will be treated separately.

## 3.5 — Session Graph

Instead of treating conversations as a flat list, represent their relationships as a directed graph.

```text
Initial architecture discussion
              │
              ├── Rust implementation
              │        │
              │        └── Performance optimisation
              │
              ├── Python implementation
              │
              └── Alternative architecture
                       │
                       └── Prototype
```

This enables conversation branching, lineage tracking, alternative implementations, session comparison and links between conversations and Git changes.

CDESK will use native agent branching capabilities where available.

## 3.6 — Agent Flight Recorder

A structured observability system for coding agents.

An agent's development activity could be represented as:

| Time | Event | Resource |
|---|---|---|
| 12:30:01 | Session started | Claude |
| 12:30:08 | File read | main.rs |
| 12:30:21 | File modified | runtime.rs |
| 12:31:02 | Command executed | cargo test |
| 12:31:05 | Test failed | Runtime tests |
| 12:31:40 | File modified | runtime.rs |
| 12:32:03 | Test passed | Runtime tests |

The goal is to answer questions such as:

- Which agent introduced a particular change?
- What happened before a test failed?
- Which sessions consumed the most resources?
- What was the repository state before an agent began working?
- How did two agents approach the same problem?

This will be based on supported agent hooks, structured events and Git metadata rather than depending entirely on terminal scraping.

## 3.7 — Context and Resource Inspector

An agent-specific observability dashboard.

| Metric | Potential source |
|---|---|
| Context window usage | Agent statusline or API |
| Input/output tokens | Structured agent events |
| Compaction events | Session metadata |
| Estimated cost | Usage and pricing information |
| CPU consumption | Operating system |
| Memory consumption | Operating system |
| Execution duration | Runtime |
| Files modified | Git |
| Tool invocations | Agent hooks |

Not every agent will expose every metric. The adapter will declare its capabilities, and unavailable metrics will remain unavailable rather than being fabricated.

## 3.8 — Agent Adapter System

MCP operations follow the same capability and permission model. Start with explicit local project declarations in Phase 1. In Phase 7 detect supported transports and authorization through client adapters. In Phase 8 add reviewed operations and tool-call evidence. In Phase 12 manage server configuration, permissions and removal. See [MCP boundaries](adr/0022-phase1.md).

CDESK should eventually support agents beyond Claude.

```text
                  CDESK Runtime
                        │
                 Adapter Interface
                        │
       ┌────────┬───────┼────────┬─────────┐
       │        │       │        │         │
     Claude   Codex   Gemini   OpenCode   Custom
```

Every adapter will expose supported capabilities through a common interface.

```rust
pub trait AgentAdapter {
    fn identity(&self) -> AgentIdentity;

    fn capabilities(&self) -> AgentCapabilities;

    fn discover_sessions(&self)
        -> Result<Vec<Session>>;

    fn prepare_launch(&self, request: LaunchRequest)
        -> Result<LaunchSpec>;

    fn parse_event(&self, event: RawEvent)
        -> Result<Option<AgentEvent>>;
}
```

This is a preliminary interface, not a frozen API. The actual design will evolve through implementation and testing.

---

# 04 — System architecture

We will use a client-daemon architecture.

```text
┌───────────────────────────────────────────────┐
│                  CLIENTS                      │
│                                               │
│       Terminal UI        CDESK CLI             │
└──────────────────────┬────────────────────────┘
                       │
                  Local IPC
                       │
┌──────────────────────▼────────────────────────┐
│                 CDESKD                        │
│                                               │
│  Workspace Manager     Session Manager        │
│  Process Supervisor    Event Bus              │
│  Git Engine            Configuration          │
│  Adapter Registry      Persistence            │
└──────────────┬─────────────────────┬──────────┘
               │                     │
┌──────────────▼──────────┐  ┌───────▼──────────┐
│     TERMINAL ENGINE     │  │   DATA LAYER     │
│                         │  │                  │
│ Windows ConPTY          │  │ SQLite           │
│ Unix PTY                │  │ Event Logs       │
│ Terminal State          │  │ Configuration    │
│ Input / Output          │  │ Session Index    │
└──────────────┬──────────┘  └──────────────────┘
               │
┌──────────────▼────────────────────────────────┐
│                 AGENT PROCESSES               │
│                                               │
│      Claude       Codex       Other agents    │
└───────────────────────────────────────────────┘
```

### Why separate the daemon from the interface?

Because a terminal interface is temporary, but the agents it manages shouldn't have to be.

```text
Open CDESK
    ↓
Start three agents
    ↓
Close CDESK
    ↓
Daemon continues running
    ↓
Reopen CDESK
    ↓
Reconnect to existing agents
```

This is fundamental to the project, not an optional feature we add at the end.

---

# 05 — Technology stack

| Component | Technology |
|---|---|
| Runtime | Rust |
| Async execution | Tokio |
| Initial TUI | Python + Textual |
| Potential native TUI | Ratatui |
| Terminal backend | portable-pty / platform-specific APIs |
| Windows PTY | ConPTY |
| Unix PTY | POSIX PTY |
| Terminal emulation | Existing VT parser/emulator components |
| IPC | Windows named pipes / Unix domain sockets |
| Database | SQLite |
| Serialisation | Serde |
| Configuration | TOML |
| Filesystem monitoring | notify |
| CLI | Clap |
| Logging | tracing |
| Git integration | Git CLI initially |
| Testing | Cargo test + pytest |
| CI | GitHub Actions |
| Documentation | Markdown |

### Why Rust?

CDESK's difficult problems involve process lifecycle management, concurrent I/O, terminal emulation, state synchronisation and operating system integration.

Rust is appropriate for those problems.

Python is useful for rapidly prototyping the interface, but I don't want us to write an entire production runtime in Python and then rewrite everything unnecessarily.

We will establish the Rust core from the beginning.

We also won't implement our own terminal emulator, database or Git implementation from scratch unless there is a compelling technical reason. CDESK's value lies in the infrastructure it builds around those components.

---

# 06 — Repository structure

We'll maintain a monorepo.

```text
cdesk/
│
├── Cargo.toml
├── README.md
├── LICENSE
├── CONTRIBUTING.md
├── CHANGELOG.md
├── SECURITY.md
├── ROADMAP.md
├── AGENTS.md
│
├── crates/
│   ├── cdesk-core/
│   ├── cdesk-daemon/
│   ├── cdesk-cli/
│   ├── cdesk-pty/
│   ├── cdesk-protocol/
│   ├── cdesk-storage/
│   ├── cdesk-workspace/
│   ├── cdesk-git/
│   ├── cdesk-events/
│   └── cdesk-adapters/
│
├── clients/
│   └── textual/
│       ├── pyproject.toml
│       ├── cdesk/
│       └── tests/
│
├── adapters/
│   ├── claude/
│   ├── codex/
│   └── examples/
│
├── config/
│   ├── default.toml
│   └── themes/
│       └── tokyo-night-storm.toml
│
├── docs/
│   ├── PROJECT_SPEC.md
│   ├── PRINCIPLES.md
│   ├── ARCHITECTURE.md
│   ├── PROTOCOL.md
│   ├── DATA_MODEL.md
│   ├── SECURITY_MODEL.md
│   └── adr/
│
├── tests/
│   ├── integration/
│   ├── fixtures/
│   └── e2e/
│
├── benchmarks/
├── scripts/
├── packaging/
└── .github/
    ├── workflows/
    ├── ISSUE_TEMPLATE/
    └── pull_request_template.md
```

This is the target repository structure. We won't create dozens of empty crates just to make the repository look sophisticated. Each module will be introduced when it has a real responsibility.

---

# 07 — Development phases

Each phase has a completion gate. We don't move forward just because some code exists.

## Phase 0 — Engineering foundation

**Version:** `0.0.1`

Establish the permanent project infrastructure.

| Task | Deliverable |
|---|---|
| Project specification | PROJECT_SPEC.md |
| Engineering principles | PRINCIPLES.md |
| Architecture | ARCHITECTURE.md |
| Development roadmap | ROADMAP.md |
| Architecture decisions | ADR system |
| Rust workspace | Cargo project |
| Python client | Isolated package |
| Configuration system | TOML |
| Automated testing | Initial tests |
| CI | Windows build workflow |
| Development bootstrap | Setup script |

**Completion gate:** A fresh clone can be built, tested and launched through documented commands.

## Phase 1 — Workspace intelligence

**Version:** `0.1.0`

Deliver the original CDESK idea properly.

| Feature | Requirement |
|---|---|
| Claude configuration discovery | Dynamic |
| Shim detection | Supported |
| Account configuration profiles | Supported |
| Project discovery | Automatic |
| Project MCP inventory | On demand in F4, declarations only |
| JSONL session indexing | Read-only |
| Conversation metadata | Extracted |
| Full-text search | Supported |
| Live refresh | Supported |
| Tokyo Night interface | Functional |
| Session resumption | Functional |

**Completion gate:** You can use CDESK to browse and resume your existing Claude sessions without manually finding directories or session IDs.

## Phase 2 — Persistent runtime

**Version:** `0.2.0`

This is where CDESK becomes more than a session browser.

| Feature | Requirement |
|---|---|
| Background daemon | Functional |
| Local IPC | Versioned protocol |
| Process supervisor | Functional |
| Windows ConPTY integration | Functional |
| Terminal input/output | Bidirectional |
| Terminal resizing | Supported |
| Scrollback | Supported |
| Attach/detach | Functional |
| Multiple agents | Supported |

**Completion gate:** Start Claude through CDESK, close the interface, reopen it and reconnect to the same running process.

## Phase 3 — Agent workstation

**Version:** `0.3.0`

Turn the runtime into a complete interactive environment.

| Feature | Requirement |
|---|---|
| Persistent sidebar | Functional |
| Multiple terminal tabs | Functional |
| Split panes | Supported |
| Keyboard navigation | Configurable |
| Agent status indicators | Live |
| Custom statusline | Functional |
| Command palette | Functional |
| Themes | Configurable |
| Ordinary terminal sessions | Supported |

**Completion gate:** CDESK can serve as your everyday Claude Code development environment without adding friction to your existing workflow.

## Phase 4 — Git isolation

**Version:** `0.4.0`

Enable concurrent development workflows.

| Feature | Requirement |
|---|---|
| Repository detection | Automatic |
| Worktree creation | Supported |
| Branch assignment | Supported |
| Agent-worktree mapping | Persistent |
| Diff inspection | Functional |
| Conflict detection | Supported |
| Merge workflow | User-controlled |
| Worktree cleanup | Safe |

**Completion gate:** Three agents can independently modify the same repository in separate worktrees, and the user can inspect and integrate their changes.

## Phase 5 — Observability

**Version:** `0.5.0`

Build the Flight Recorder.

| Feature | Requirement |
|---|---|
| Structured event bus | Functional |
| Agent hooks | Supported |
| Activity timeline | Functional |
| Token tracking | Where available |
| Cost tracking | Where available |
| Context inspector | Where available |
| Git state snapshots | Supported |
| Session reports | Exportable |
| Resource monitoring | Functional |

**Completion gate:** A user can investigate a completed agent session and reconstruct its observable development activity.

### Developer workflows within the existing gates

Keep the original exit criteria below. The [tool survey](TOOL_RESEARCH.md) and [agent architecture survey](AGENT_RESEARCH.md) describe alternatives, interfaces and experiments. These are planned additions.

| Phase | Proposed work and boundaries |
|---|---|
| 6 | Extend Ctrl+P to find commands, sessions, projects, files and literal line matches. Start with an explicit project scope. Use search results to annotate lineage with file references and commits. Keep graph storage independent of any search backend. |
| 7 | Build a shared adapter contract for launch, resume, fork, context limits and reported usage. Add a local context preview, then a user-approved handoff between providers or accounts. Preserve the initial conversation. |
| 8 | Add reviewable proposals for agent actions, resource limits, deterministic transforms and optional Git and PR workflows. Prefer client enforcement where available. Clearly mark observation-only actions. |
| 9 | Harden the delivered set. Benchmark cold start, idle memory and search. Evaluate Rust hot paths and a small Ratatui prototype against the same Textual workload only if measurements justify it. |
| 10 | Ship a documented stable interface, upgrade and rollback path. No experimental integration is required for first launch. |

#### Proposed context and handoff contract

`cdesk context` previews a project map. A query such as `cdesk context "fix authentication" --diff --budget 8000 --format markdown` selects relevant changes, symbols and lines. Show path, revision, reason, estimated size and exclusions. Cap input bytes, total output and elapsed work. Label estimates and handle oversized or missing files. Deny sensitive paths before reading. Scan the assembled preview again, including diffs. Copy or export only on request.

`cdesk handoff` assembles the objective, decisions, completed work, tests, unresolved errors, relevant changes and next steps. Include provenance and let users edit or remove each part. A new agent gets only approved content. Require a destination preview and explicit confirmation to send. Never infer hidden reasoning or copy credentials. Missing evidence stays unknown. For unsupported native forks, label the new conversation as a handoff.

Approvals show the agent, workspace, requested action, affected resources, diff when available and expected consequences. Support inspect, approve once and reject for intercepted actions. Expire on changed input, timeout or disconnect. The inspector separates measured process CPU and memory, GPU and VRAM where available, provider-reported usage and estimated spend. Avoid double counting shared model servers.

## Phase 6 — Session graph

**Version:** `0.6.0`

Introduce conversation lineage and alternative development paths.

| Feature | Requirement |
|---|---|
| Session branching | Adapter-dependent |
| Parent-child relationships | Persistent |
| Graph visualisation | Functional |
| Branch comparison | Supported |
| Session annotations | Supported |
| Git commit associations | Supported |

**Completion gate:** A user can branch a conversation into alternative approaches, execute them independently and inspect their relationships.

## Phase 7 — Multi-agent platform

**Version:** `0.7.0`

Remove Claude-specific assumptions from the user-facing product.

| Feature | Requirement |
|---|---|
| Adapter capability system | Stable |
| Codex adapter | Functional |
| Additional agent adapter | Functional |
| Agent-specific configuration | Supported |
| Unified session model | Functional |
| Adapter SDK | Documented |
| Agent comparison | Supported |

**Completion gate:** At least two distinct coding agents can run concurrently inside the same CDESK workspace.

## Phase 8 — Agent orchestration

**Version:** `0.8.0`

Introduce higher-level development workflows.

| Feature | Requirement |
|---|---|
| Task queues | Supported |
| Agent dependencies | Supported |
| Execution pipelines | Supported |
| Completion notifications | Supported |
| Test-based validation | Supported |
| Resource budgets | Configurable |
| Approval checkpoints | Supported |

For example:

```text
                   User task
                       │
                Architecture agent
                       │
             ┌─────────┴─────────┐
             │                   │
       Frontend agent       Backend agent
             │                   │
             └─────────┬─────────┘
                       │
                  Testing agent
                       │
                   User review
```

The orchestration layer should remain optional. CDESK must work equally well for someone running one interactive agent.

## Phase 9 — Production hardening

**Version:** `0.9.0`

Focus on reliability rather than new features.

| Area | Target |
|---|---|
| Crash recovery | Tested |
| Database migrations | Supported |
| IPC security | Audited |
| Credential handling | Audited |
| Windows compatibility | Tested |
| Linux compatibility | Tested |
| Performance | Benchmarked |
| Memory usage | Benchmarked |
| Installation | Automated |
| Uninstallation | Safe |
| Documentation | Complete |

**Completion gate:** Someone unfamiliar with the project can install it and use it without assistance from us.

## Phase 10 — Stable release

**Version:** `1.0.0`

A complete, documented, extensible agent workstation.

Stable protocol, configuration format, adapter contracts, installation process and core feature set.

---

## Phase 11 — Optional developer tools

Add opt-in adapters for Docker and service logs, disk and process inspection, API and schema debugging, streaming JSON/YAML, local model search and log analysis. Preview cleanup, service changes and tunnels before action. Natural-language shell suggestions remain editable text. Validate cancellation, redaction and missing-tool behavior for each adapter.

## Phase 12 — Remote workspaces and extensions

Connect SSH workspaces through existing multiplexers. Show whether a process survives only local UI detachment or a remote network interruption. Require explicit remote identity, host verification and reconnect tests. Publish versioned extension contracts for niche SaaS and hardware clients, dotfiles, secret managers, short documentation and optional media controls. Require explicit permissions, reversible enablement and an uninstall test.

# 08 — Long-term experimental features

These are deliberately excluded from the initial stable release requirements.

| Feature | Concept |
|---|---|
| Deterministic activity replay | Reconstruct recorded agent activity |
| Agent benchmarking | Compare agents on identical tasks |
| Semantic session search | Search historical conversations by meaning |
| Context provenance | Identify sources contributing to agent context |
| Remote runtime | Attach to agents running on another machine |
| Distributed execution | Manage agents across multiple machines |
| Container isolation | Stronger execution boundaries |
| Agent communication | Controlled exchange of tasks and results |
| Plugin ecosystem | Third-party CDESK extensions |
| Workspace time travel | Explore recorded repository states |

These could eventually become separate major releases.

---

# 09 — Development governance

This is how we'll ensure we don't lose track of the project across conversations.

### Research loop for every feature

1. Specify one user task, success measure, constraints and failure case. Read the existing implementation and related issues.
2. Compare the current behavior, mature tools and libraries using upstream specifications, code, release notes and licenses. Record source links, date and versions. Prefer maintained machine-readable interfaces.
3. Run a tiny isolated probe before committing to architecture. Check Windows paths, missing binaries, offline behavior, malformed output, permissions, cancellation and realistic cost where applicable.
4. Investigate gaps and contradictory results. Reproduce the failing case with another implementation or version. Choose reuse, a thin adapter, a native primitive or deferral and document why.
5. Ship the smallest tested increment. Record evidence and open questions. Revisit the comparison when formats, dependencies or workloads change.

### Permanent project documents

| Document | Purpose |
|---|---|
| `PROJECT_SPEC.md` | What CDESK is and what it must achieve |
| `PRINCIPLES.md` | Permanent engineering constraints |
| `ROADMAP.md` | Phases and completion gates |
| `ARCHITECTURE.md` | Current system architecture |
| `AGENTS.md` | Instructions for AI coding assistants |
| `CHANGELOG.md` | Implemented changes |
| `SECURITY_MODEL.md` | Security assumptions and boundaries |
| `docs/adr/` | History of architectural decisions |

### Architecture Decision Records

Whenever we make a significant technical decision, we'll document it.

For example:

```text
ADR-0001: Adopt client-daemon architecture

Status: Accepted

Context:
Agent processes must survive the termination
of the terminal interface.

Decision:
Separate process supervision into cdeskd.

Alternatives:
- Single-process application
- External terminal multiplexer

Consequences:
- Requires IPC
- Enables persistent execution
- Allows multiple clients
```

This prevents us from repeatedly debating decisions we've already made without understanding why they were made.

### Definition of done

A feature is complete only when its implementation, tests, error handling, documentation, security implications and integration with the existing architecture have been addressed.

We'll also maintain a requirements traceability system so that implementation tasks can be linked back to specific project goals.

---

# 10 — Success criteria

These are proposed engineering targets, not measured results.

| Metric | Target |
|---|---|
| Interface startup | Under 1 second with daemon running |
| Idle daemon memory | Under 50 MB, excluding agents |
| Concurrent agents | At least 10, hardware permitting |
| Session index capacity | 10,000+ sessions |
| Indexed search latency | Under 100 ms |
| Terminal responsiveness | No noticeable CDESK-induced input lag |
| Interface disconnection | No agent termination |
| Original history modifications | Zero |
| Mandatory CDESK cloud services | Zero |
| Installation | Single installer or package-manager command |

Additional design goals are a cold interactive launch below 250 ms, idle CPU below 0.5% of one core, combined idle CDESK memory below 50 MiB, and a palette response below 50 ms. Report hardware, sample counts, median and p95, including a cold run and warm repeats. Measure the UI and daemon separately and together. Report external clients separately. Require zero idle animation redraws, zero automatic network requests from CDESK, and no mandatory external utilities or AI accounts for a basic shell. These are provisional targets. Record observed results in [performance notes](PERFORMANCE.md).

---

# 11 — Current work

Early Alpha 4 is published. Finish the pre-6 validation tasks on the [roadmap](../ROADMAP.md) before starting the session graph. The original bootstrap instructions are historical. Follow [the guide](GUIDE.md) for installation. Checkpoints follow each pair of major milestones. Patch and preview releases do not advance the count.
