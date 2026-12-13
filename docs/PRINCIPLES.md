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


