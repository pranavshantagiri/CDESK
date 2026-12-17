# 0012. Local Git worktrees for concurrent agents

## Context

Several agents need independent indexes and files while sharing Git objects. An accidental merge, cleanup or checkout switch could disrupt another agent. The default picker must work without Git or a background service.

## Alternatives

A full clone per agent duplicates history. A common checkout shares uncommitted edits. A second workspace database can drift after Git operations outside CDESK.

## Decision

Run Git on demand from a trusted main checkout. Create a linked checkout from the current committed HEAD with a unique codex/cdesk branch. Store the agent label in the branch and match it to a dedicated directory and an ownership marker in Git's per-worktree administrative directory. Use porcelain records and validate the checkout, target branch, tips and ownership again before actions. Locks block mutation. Review committed differences from the merge base, tracked pending edits against HEAD and status names for other files.

Use Git 2.38 or newer for merge-tree conflict preflight. Merge an explicit commit only after confirmation. Refuse pending edits and untracked files on either side. Allow ignored build outputs during integration and ask Git to protect ignored paths against overwrite. Cleanup requires a merged tip, no work in progress and no untracked or ignored files. Use ordinary Git worktree removal and retain the branch.

## Consequences

Agent changes must be committed before integration. A refresh is required after a branch moves. The marker prevents accidental adoption of lookalike checkouts. Changing a managed branch or moving a checkout outside CDESK can require manual recovery through Git. Conflict preflight may add temporary Git objects. Checks do not provide an atomic lock against concurrent external processes. Stop writers before merging or removing. Native Git configuration, hooks and filters can run in a trusted project. The feature provides file separation, not a security sandbox.
