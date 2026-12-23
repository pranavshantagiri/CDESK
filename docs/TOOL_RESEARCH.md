# Everyday terminal tools

Research pass on 2026-12-23 for the [roadmap](../ROADMAP.md). These are design candidates. The only local experiments in this document were executable discovery, version checks and read-only searches. No tool was installed, no container was queried and no remote session was opened.

## Start with the cheapest useful path

1. **Map the existing workflow.** [Home commands](../clients/textual/cdesk/controls.py) already reach the picker. [Workstation](../clients/textual/cdesk/workstation.py) already hosts interactive programs. Put the next action in the palette and avoid adding permanent panels.
2. **Check the upstream contract.** Prefer supported machine-readable output for results CDESK must understand. Let interactive tools own their own tab, prompts and key bindings. Avoid scraping rendered terminals.
3. **Probe the assumption.** Test installed and absent tools in disposable Windows workspaces. Compare results against the tool run directly. Record the client version, platform, input size, permissions, failure modes and measured overhead. Test WSL and remote paths separately from native Windows.
4. **Revisit the choice.** Before implementation, recheck supported versions, maintenance, advisories, licenses and redistribution terms. Compare an existing CDESK path, a CLI and a library where practical. Adopt the simplest option that passes the task tests. Reopen the decision if the CLI format changes, a dependency regresses startup or users cannot complete the workflow.

**Windows sample.** PowerShell resolved rg 15.2.0, Git 2.44.0.windows.1, gh 2.93.0, Docker CLI 29.5.2, ssh and Ollama. It did not resolve fd, fzf, lazygit, delta, jq, yq, Zellij, tmux, Dust, age, SOPS or tldr. This describes one PATH. A detected executable says nothing about a running daemon, authentication or authorization.

## First candidate — jump to code

The user wants filenames and exact line hits without waiting for an index. Start with one optional [ripgrep](https://github.com/BurntSushi/ripgrep/blob/master/GUIDE.md) backend for both. Compare [fd](https://github.com/sharkdp/fd) when richer filename filters matter. [fzf](https://github.com/junegunn/fzf) is a useful standalone picker. CDESK already has a picker, so benchmark [nucleo-matcher](https://docs.rs/nucleo-matcher/latest/nucleo_matcher/) for in-process fuzzy ranking before introducing a nested TUI. For portable builds without rg, evaluate the [ignore walker](https://docs.rs/ignore/latest/ignore/struct.WalkBuilder.html) against Git's file list and a bounded native reader. Include folders outside Git.

From the checkout root at c499b7e, capture bytes directly from each child without a shell pipeline.

```text
rg --no-config --files --null clients/textual/cdesk
rg --no-config --json --fixed-strings -- "def commands(app)" clients/textual/cdesk/controls.py
rg --no-config --json --fixed-strings -- "--absent-CDESK-81" clients/textual/cdesk/controls.py
```

| Observed | Implication |
| --- | --- |
| 28 NUL-delimited entries, exit 0 | Stream paths and rank candidates without launching another process per file. |
| One match at line 51 among begin, match, end and summary events | Only match events become results. Recheck files on open. |
| No matches, exit 1, 263 bytes of summary output | Show an empty result. Distinguish tool errors and cancellation from no hits. |

The [JSON printer contract](https://docs.rs/grep-printer/latest/grep_printer/struct.JSON.html) distinguishes UTF-8 text and encoded bytes. Keep byte offsets separate from terminal cell columns. Render untrusted filenames and lines as literal text. Start with literal search, preserve ignore rules, cap preview length and result count, and cancel superseded requests. Ignore rules alone cannot classify secrets. Apply separate exclusions and require review before copying search output into provider context.

Before shipping, compare cold and warm first-result time, peak child plus parent memory, cancellation latency and missed matches across small, 10k and 100k file fixtures. Include untracked files, nested ignores, binaries, long lines, spaces, Unicode, junction loops, leading dashes, read failures and stale results after a folder switch. These are proposed workloads, not measured performance.

## Reuse decisions for the remaining workflows

| Task | Starting point and alternatives | Evidence required before enabling |
| --- | --- | --- |
| Stage hunks, inspect diffs, check out PRs | Keep [review](../clients/textual/cdesk/review.py) and [worktree isolation](../clients/textual/cdesk/isolation.py). Offer [Git patch staging](https://git-scm.com/docs/git-add) in a tab. Use [gh PR list](https://cli.github.com/manual/gh_pr_list) with explicit JSON fields, then a separate [checkout](https://cli.github.com/manual/gh_pr_checkout) action. [lazygit](https://github.com/jesseduffield/lazygit) and [delta](https://github.com/dandavison/delta) remain optional views. | In a disposable repository, compare the index before and after staging one hunk. Test dirty trees, fork targets, detached HEAD, missing login, offline listing and cancel before checkout. Never change global pager settings. |
| Inspect APIs and transform data | Use [HTTPie](https://httpie.io/docs/cli) interactively or the existing HTTP client for fixed probes. [jq streaming](https://jqlang.org/manual/) emits path and value events, so use a streaming-aware filter. Compare [jnv](https://github.com/ynqa/jnv) for interactive JSON, [Mike Farah's yq](https://github.com/mikefarah/yq) for YAML and a draft-compatible [JSON Schema validator](https://json-schema.org/tools) for validation. | Identify the yq implementation. Test a large input under a memory limit, malformed data, unsupported schema drafts and redirects. Disable remote schema resolution by default. Keep auth headers and response bodies out of history and recorder events. |
| Spot runaway processes and large folders | Extend [existing process counters](../clients/textual/cdesk/measure.py) using [Windows memory data](https://learn.microsoft.com/en-us/windows/win32/api/psapi/nf-psapi-getprocessmemoryinfo) and [volume free space](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getdiskfreespaceexw). Compare [Dust](https://github.com/bootandy/dust) for folder scans. Offer [htop](https://htop.dev/), df and du in an appropriate Unix environment. | Stop sampling when hidden. Check PID reuse, inaccessible folders, sparse files and hard links. Distinguish logical size from reclaimable space. Start read-only, never infer deletion permission from a size scan. |
| Persistent remote shells | Keep local ConPTY and [persistent hosts](../clients/textual/cdesk/persistent.py). Use [Windows OpenSSH](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh-overview) when available. Offer remote [tmux](https://github.com/tmux/tmux/wiki/Getting-Started) or [Zellij](https://zellij.dev/documentation/) for detached jobs. Evaluate [Mosh](https://mosh.org/) separately for roaming connections and its UDP requirements. | A local tab cannot guarantee remote process survival. Test dropped connections, client restart, absent remote multiplexer and changed host keys. Keep host verification and credential prompts in the client. |
| Inspect containers and development services | Use [Docker logs](https://docs.docker.com/reference/cli/docker/container/logs/) with a validated positive tail count. Invalid values can return all logs. Offer [lazydocker](https://github.com/jesseduffield/lazydocker) and [ctop](https://github.com/bcicen/ctop) as optional tabs. Treat [zrok sharing](https://netfoundry.io/docs/zrok/concepts/sharing/) as an explicit network action. | Confirm Docker context, project and container identity. Test absent daemon, log floods and cancellation. Separate viewing, restarting and removing resources. For sharing, preview audience and port, require confirmation and expose a stop action. |
| Dotfiles and secrets | Evaluate [Stow](https://github.com/aspiers/stow) for symlink layouts in supported environments. Delegate encryption to [age](https://github.com/FiloSottile/age) or [SOPS](https://github.com/getsops/sops) and managed secret injection to [Doppler CLI](https://docs.doppler.com/docs/cli). Keep key custody outside CDESK. | Use disposable secrets to verify no plaintext appears in argv, exports, diagnostics or context packs. Exercise symlink restrictions, existing-file collisions and missing keys. No automatic dotfile deployment. |
| Quick references and optional media | Offer cached [tldr](https://github.com/tldr-pages/tldr) examples. Keep [CLIAMP](https://github.com/bjarneo/cliamp) an optional external tool with no background playback or content bundled by CDESK. | Test missing caches offline. Treat command examples as text. Check Windows build and launch behavior before listing any external client as supported. |
| Local AI shortcuts | Reuse [model discovery](../clients/textual/cdesk/models.py). Compare [Ollama embeddings](https://docs.ollama.com/api/embed) with [llama.cpp server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) for opt-in semantic search. Keep literal search available independently. | Use synthetic notes, measure retrieval quality and cold model memory, invalidate stale vectors, test a stopped server and verify no cloud fallback. Show generated commands for inspection only. |

## Integration boundary

Resolve tools only on demand. Pass arguments separately, reject unexpected project-local executables and constrain each child to the chosen workspace. Keep executable discovery separate from connecting to a service. Require explicit user intent before sending data, creating a share, modifying the index or restarting a service. A program launched interactively controls its own actions. Label any such limits in the UI and never promise interception without a tested enforcement mechanism.
