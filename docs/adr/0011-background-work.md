# 0011. Keep background work bounded

## Context
A warm history scan could occupy the UI thread for tens of milliseconds. F8 started a new host-list process every four seconds. Git output was captured in full before display limits applied.

## Alternatives
A filesystem watcher adds a persistent dependency and invalidation rules. A separate history database would persist user data. A manual-only sidebar would miss changes while visible.

## Decision
Use directory metadata to rank candidates and verify file identity before reusing a summary. Run one idle scan on a private cache and discard results after a profile change, manual reload or navigation. Back off unchanged host discovery to sixteen seconds and suspend it while hidden. Keep F4 immediate. Limit Git command output before decoding.

## Consequences
Initial and manual history scans remain synchronous. External host changes can take up to sixteen seconds to appear. Large Git changes require an external viewer for the complete patch. No new service, credential or configuration is needed.
