# Agent workflows and reuse decisions

Research snapshot, 2026-12-23. These are proposals for the [master plan](PROJECT_SPEC.md), subject to the [active gate](../ROADMAP.md). The source review below establishes candidates. It does not establish Windows compatibility, local performance or authorization for live tests.

## Context packs and repository intelligence

**First pass.** [Repomix](https://repomix.com/guide/security) integrates [Secretlint](https://github.com/secretlint/secretlint) when packing files. [Aider's repository map](https://aider.chat/docs/repomap.html) ranks symbols and references within a token allowance. Benchmark both approaches on disposable repositories before implementing a new index. A general repository dump is a poor default for a small task.

**Second pass.** Reuse [Git's tracked and untracked file enumeration](https://git-scm.com/docs/git-ls-files) with NUL delimiters. For a non-Git folder, evaluate Rust's [ignore walker](https://docs.rs/ignore/latest/ignore/struct.WalkBuilder.html). Skip links and junctions, secrets, binaries, oversized files and generated trees. Apply explicit exclusions to tracked files and diffs too. Ignore rules and secret detectors can miss sensitive content. Keep the selection local until the user reviews the final text.

**Build and verify.** Start with an on-demand preview of selected paths, symbols, changed hunks and surrounding lines. Include source locations and describe omissions. Rank explicit selections first, then changed and matching files. Break ties by relative path. Count the serialized result including headings. [tiktoken](https://github.com/openai/tiktoken) is a candidate for known compatible encodings. Label unknown token counts as estimates and enforce a separate byte ceiling. Require a known tokenizer before claiming an exact token limit. Compare recall of a preselected relevant-file set, cold latency, peak memory and output size at identical budgets. Test Unicode paths, tracked secrets, symlink escapes, truncation and cancellation. Launch no indexer at startup.

## Session lineage and handoff

**First pass.** The [Agent Client Protocol session lifecycle](https://agentclientprotocol.com/protocol/session-setup) distinguishes replay and resume capabilities. Verify the installed adapter advertises each operation before offering it. Session IDs belong to a provider and profile.

**Second pass.** [Flight Recorder](FLIGHT_RECORDER.md) keeps bounded evidence and omits prompts, filenames and tool arguments. A handoff needs a user-supplied objective and explicitly selected context. Preserve that recording boundary. Associate session graph nodes with a Git base, worktree and parent. Distinguish native forks, resumed sessions and new conversations started from reviewed summaries.

**Build and verify.** Export a versioned local document containing the objective, reviewed decisions, changed paths, evidenced test outcomes, unresolved questions and optional snippets. Show the destination client and profile before transfer. Treat repository text as untrusted input. Never copy credentials, submit automatically or overwrite source transcripts. Check the base before reuse. Test an unavailable adapter, stale Git state, canceled transfer, source transcript hashes, divergent branches, and two fresh client conversations using disposable data. Measure how many facts survive the transfer and how many require correction.

## Approvals and replay

**First pass.** [Claude Code hooks](https://code.claude.com/docs/en/hooks) distinguish pre-tool decisions from success and failure events. [Codex App Server](https://developers.openai.com/codex/app-server/) provides structured requests for command, file and permission decisions. [OpenCode permissions](https://opencode.ai/docs/permissions/) vary across client generations. Check the exact installed protocol and settings before selecting a control path.

**Second pass.** An embedded terminal alone cannot guarantee interception. For each adapter and action report one of three states. CDESK can enforce the decision, the native client decides, or CDESK can only observe it. A tool event recorded after execution is evidence only. Do not silently modify global permissions.

**Build and verify.** For supported requests show the operation, target, working directory, redacted command or diff, scope and requesting session. Bind one approval to one request. In CDESK-managed execution, cancel on timeout, disconnect or changed inputs. Keep denial distinct from execution failure. Replay a timeline without running commands again. Use harmless fixtures for deletion, migration, package installation, push, outbound access and elevation prompts. Assert denied requests produced no side effect, duplicates cannot execute twice and concurrent sessions cannot authorize each other. For the current [live hook gate](https://github.com/pranavshantagiri/CDESK/issues/13), compare one approved read and one harmless failed lookup against the timeline in an already trusted project.

## Local AI

**First pass.** Reuse the [existing Ollama checks](../scripts/check_ollama.py). The [embedding endpoint](https://docs.ollama.com/api/embed) supports batches and explicit truncation behavior. [llama.cpp's server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) offers another local runtime to evaluate separately. Keep its installation optional.

**Second pass.** A chat-capable tag may lack embeddings. Probe capabilities independently. Benchmark lexical search before enabling semantic retrieval. For an opt-in local index, use bounded chunks, a model identity and file fingerprints. Invalidate changed or removed entries. Keep indexes private and deletable. Verify a local route without hosted fallback. A loopback endpoint alone cannot guarantee that its upstream is offline.

**Build and verify.** Trial note search, log anomaly explanation and natural-language command drafts on synthetic inputs. Redact logs before inference. Keep command drafts editable and require separate confirmation to execute. Compare retrieval quality and anomaly false positives with deterministic baselines. Measure cold load, warm latency, memory after release and behavior when the server stops. Verify no traffic leaves an isolated runner and that missing weights never trigger an implicit download.

## Deterministic utilities and service adapters

**First pass.** Try [ast-grep](https://ast-grep.github.io/guide/introduction.html) for structural matches before writing parsers. Evaluate [JSON Schema](https://json-schema.org/draft/2020-12) for typed inputs and outputs and [OpenAPI Generator](https://openapi-generator.tech/docs/generators/python/) for a reviewed service specification. [MCP tools](https://modelcontextprotocol.io/specification/2025-06-18/server/tools) are an optional interface for exposing a bounded operation to compatible clients.

**Second pass.** Select one wrapper only after confirming a recurring task, available API, permissions and failure modes. A useful first study is a read-only PostgreSQL schema summary using [information_schema.columns](https://www.postgresql.org/docs/current/infoschema-columns.html). Scope by an approved table list. Omit row contents by default. Limit optional samples to explicitly approved fields and rows, redact before display and test on synthetic data.

**Build and verify.** Keep the underlying operation callable without an LLM. Start with parse, validate and preview. Require explicit approval before any write. Prefer an existing formatter or conversion library over model-generated transformations. Use typed arguments, bounded responses, explicit timeouts and stable machine-readable errors. Compare known-good outputs for precision, ordering, malformed input and Unicode. Test a local mock service for pagination, rate limits, authorization failure and retries. Never retry a non-idempotent write automatically. Keep credentials outside logs and generated code.

## Before promoting any candidate

Record the release or commit reviewed, license and redistribution terms, supported Windows versions, actual dependencies, cold and idle costs, data leaving the machine and the uninstall path. Run the smallest local prototype against the current baseline. Keep a fallback when the tool is missing. Revisit a rejected candidate only when new evidence changes the decision. Add measured findings to the relevant ADR and [progress log](PROGRESS.md), keeping live and simulated results distinct.
