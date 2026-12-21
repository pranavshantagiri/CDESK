# 0013. Optional foreground Flight Recorder

## Context

A developer needs to see which tool failed, how the working tree changed and what the client reported about usage. Capturing terminal text would also collect sensitive prompts and output. F7 and F8 hosts can outlive their viewers, so a viewer alone cannot establish when a job finished.

## Alternatives

A system-wide watcher would add idle work and expand the trust boundary. Inferring usage from terminal escape sequences would mislabel estimates as facts. A persistent helper per terminal would add memory and lifecycle management.

## Decision

Use a separate, explicit foreground launch. The existing picker process waits for the client. The normal picker and persistent terminal routes do not initialize storage or schedule samples. Read Windows process counters for the direct child without a helper process. At launch and completion, run one bounded Git status each using optional locks disabled. Store the HEAD identifier, dirty flag and changed path count. Exclude filenames, contents, command arguments and terminal data.

Use a local SQLite event log so a client hook can publish structured metadata while the foreground process waits. Accept a small event vocabulary and validate fields before storing them. Keep hook input distinct from observations made by CDESK. Report unavailable measurements honestly. Export and deletion are explicit actions.

## Consequences

A recorded run cannot detach like an F7 host. Closing the supervising process can leave a partial timeline. Shell commands need instrumentation to report tool events. A Git snapshot describes the whole worktree, including other writers. Direct process samples exclude subprocesses and external inference servers and can miss brief peaks. Account switching does not separate the Windows user's local recorder history.
