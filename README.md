# CDESK

[Progress log](docs/PROGRESS.md) · [Optimization reports](docs/PERFORMANCE.md) · [Roadmap](ROADMAP.md)

## Install on Windows x64

**Already installed?** Open PowerShell in any trusted project folder and type `cdesk`. Check the launcher with `where.exe cdesk`. Pick one installation method to avoid conflicting commands.

### Install from GitHub with Scoop

If you use [Scoop](https://scoop.sh/), run these commands in PowerShell. This installs **Early Alpha 2**, the published preview. The illustrated Home below is still in development.

```powershell
scoop install https://raw.githubusercontent.com/pranavshantagiri/CDESK/codex/early-alpha/cdesk.json
cdesk
```

Close CDESK before upgrading. Run `scoop update cdesk` to get the version listed in [the manifest](cdesk.json). Uninstall with `scoop uninstall cdesk`. Scoop handles the command, checksum and package folder. The manifest tracks published stable versions after this initial preview. New development commits do not update installed copies.

### Download without a package manager

1. Open [Early Alpha 2](https://github.com/pranavshantagiri/CDESK/releases/tag/v0.3.0-alpha.2) and download **CDESK-Early-Alpha-windows-x64.zip** and **SHA256SUMS.txt**.
2. In Downloads, run `Get-FileHash .\CDESK-Early-Alpha-windows-x64.zip` and compare the hash with the text file.
3. Extract the **entire ZIP** into a new folder. Open **cdesk-ui** and double-click **cdesk-ui.exe**. This portable option requires no PATH changes. To update, download a newer [release](https://github.com/pranavshantagiri/CDESK/releases) into a separate folder.

### Development install with uv

After [source setup](#try-it-on-windows), close CDESK and run the following in the checkout. This installs the Python client with its local Rust daemon through [uv tools](https://docs.astral.sh/uv/guides/tools/). It replaces the existing uv-managed cdesk-client. Repeat from a newer trusted checkout to update. Use `uv tool uninstall cdesk-client` to remove this installation.

```powershell
cargo build --release --locked -p cdesk-daemon
.\.venv\Scripts\python.exe scripts/install_dev.py
uv tool update-shell
```

Open a new terminal and type `cdesk`. **F1** opens Models. **F5** there finds installed Ollama models. **F8** opens the workstation. [Models and privacy](docs/MODELS.md)

### Meet Pip

Press **F2** and use the arrow keys to preview four scenes. **Enter** saves, **Esc** cancels, and **C** overrides monochrome. At 84 columns by 30 rows or larger, Pip appears above illustrated project actions. Smaller windows keep the actions compact.

![Forest preview with Pip among wildflowers](docs/forest.svg)

### Pick a project on the development branch

Click a large button at the top of Home or use its shortcut.

| Key | Action | What happens |
| --- | --- | --- |
| Alt+1 | Open folder | Enter a trusted path, or Tab to browse. Select a directory to explore it, then press Enter in the path field to open it. |
| Alt+2 | Recent projects | Reopen one of the last 12 chosen folders or a project in the active Claude history. |
| Alt+3 | GitHub repo | Choose from up to 40 repositories or enter `owner/repo`. Review the destination and press Enter to clone into a new folder. |

Open an existing checkout with Alt+1. GitHub cloning requires Git and a signed-in GitHub CLI on PATH. Use `gh auth login` outside CDESK if needed. Local choices work offline. Check that you trust the repository before cloning or starting tools. A failed clone may leave a partial folder.

The selected folder becomes the working directory for new launches in this CDESK process. Existing terminals and resumed chats keep their own locations. Ctrl+R changes the visible history, leaving the working directory intact. Recent folder paths are stored locally in `~/.cdesk/folders.json`. Delete that file to forget explicit selections.

**Development branch home.** Ctrl+N opens Models if no Claude launcher is available. Start with up to six recent projects in the selected Claude profile. Enter resumes the newest chat in the highlighted project. Alt+D opens its other chats. Ctrl+R switches between projects and recent chats, or returns from one project. Search also matches recorded model names. Click the shortcut labels or use the keyboard.

**Other histories.** Alt+C opens the installed [Codex resume picker](https://developers.openai.com/codex/cli/reference/) across folders. Alt+O requests up to 20 [OpenCode sessions](https://opencode.ai/docs/cli/commands) on demand. Check the folder before resuming. In F3 highlight Codex or OpenCode and press Ctrl+S for a local status check. OpenCode reports a credential count when available. ChatGPT web history and Agnes accounts remain outside CDESK. Client availability alone says nothing about sign-in.

Find a Claude conversation, switch profiles or reconnect to a running terminal on Windows. Start with `.\cdesk.cmd` after [setup](#try-it-on-windows).

CDESK is the terminal workspace. It starts installed clients on demand and leaves authentication to them. [Agent Studio](https://github.com/pranavshantagiri/agent-studio) is a separate project that can run its agents inside CDESK terminals; the optional F9 Studio screen only reads the files it documents and stays empty when no studio is present.

| Key | Action |
| --- | --- |
| F1 | Launch a model |
| F2 | Preview skins |
| F3 | Accounts and conversation sources |
| F4 | Browse skills and plugins |
| F5 | Refresh |
| F6 | Search conversation text |
| F7 | Open persistent terminals (optional Rust build) |
| F8 | Work in tabs or split panes (optional Rust build) |
| F9 | Watch and steer Agent Studio workers (optional) |
| Ctrl+T | [Record and inspect a foreground run](docs/FLIGHT_RECORDER.md) (source build) |
| Ctrl+O | Manage Git worktrees in the launch directory (source build) |
| Ctrl+P | Find a command by name |
| Ctrl+G | Review Git changes for the highlighted workspace |

In a trusted project, highlight a session and press **Ctrl+G**. The review covers current repository changes from all authors. **Tab** switches between staged and unstaged, **S** toggles split and unified layouts, **F5** reloads and **Esc** returns to your filter. Wide terminals start in split mode. Untracked files show names only. Submodule changes are excluded. The preview shows up to 1,200 lines and 1,000 characters per line.

**Switch Claude accounts without logging out.** Press **F3**, then **Claude Code**, to choose a local profile, then **Enter** to resume a session or **Ctrl+N** to start Claude in the current directory. The picker closes when Claude starts. Open CDESK again to switch back. Existing Claude processes keep their own accounts.

In development builds press **Ctrl+Delete** in F7 or F8 and confirm with **Y** to stop a host. **Esc** cancels. In Skins, **C** toggles full color and **Enter** saves.

In the source build, press **F12** inside F8 to switch between a compact status line and host details for the current workstation. This leaves the terminal output and host list visible.

## Parallel work in Git

In the source build, start CDESK inside a trusted repository's main checkout. Press **Ctrl+O** in the picker or workstation. Git 2.38+ is needed for conflict checks. Build the Rust daemon for terminal launches and cleanup.

1. Press **N** and enter an agent label such as `docs`. The new branch starts at the current commit. Uncommitted files stay in the main checkout.
2. Select a row. Press **F1** for a model client or **F2** for a shell in that checkout. Repeat for another agent. Worktrees are separate folders with shared Git history. Git hooks, filters and model tools can run with your permissions.
3. Commit inside the individual worktree. Exit its terminal when finished. Return to **Ctrl+O**, press **F5** and use **Enter** to inspect the committed diff, local edits and conflict result.
4. Press **M** and type the agent label to merge the displayed commit into the current main-checkout branch. Resolve conflicts separately, then refresh. The main checkout and agent must have no pending edits or untracked files.
5. **Delete** and the agent label remove a merged, clean worktree. Ignored files, locks or a running CDESK terminal at that path block cleanup. Close external writers yourself. The branch remains available.

Managed folders live under `~/.codex/worktrees/cdesk-<label>-<id>/<repo>`. Use `git worktree list` for recovery after renaming or moving a checkout. The worktree screen has no background Git polling.

## Accounts

In F3 under Claude Code, highlight a profile and press **Ctrl+S** to check its sign-in status through native Claude Code. This leaves your selection unchanged. CDESK shows a status label only. Shell authentication overrides can make the result unknown.

CDESK starts with your usual launcher. The Accounts menu also looks for `~/.claude` and `~/.claude-*` folders with projects or settings. Select with the arrow keys and Enter. Escape cancels. F5 refreshes the selected profile. Restarting CDESK returns to the launcher default.

Each account needs its own [Claude Code sign-in](https://code.claude.com/docs/en/authentication). For an unsigned profile, choose it and press Ctrl+N to sign in through Claude. The menu shows folder names, not verified identities. If two profiles share a projects directory, both show the same history and the menu marks them **shared history**.

Alternate profiles require native `claude.exe` on PATH. CDESK sets `CLAUDE_CONFIG_DIR` for that child process only. It never logs you out or copies credentials. Use a shell without API key or provider overrides. Only select trusted profiles and workspaces.

## Session browser

Find a recent Claude Code conversation and reopen it in its original folder.

Press **F6** for message search. Enter a phrase and press **Enter** to scan the selected profile's transcripts in the background. Up to 50 matching conversations appear newest first with a matching excerpt. Choose a result and press Enter to resume, Ctrl+F to edit or Esc to cancel. Search reads user and assistant text and skips tool payloads. No search database is written.

## Try it on Windows

From the repository root with Python 3.11+ and Claude Code on PATH, run

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install ./clients/textual
.\cdesk.cmd
```

After setup, just run `.\cdesk.cmd`. Type a project name or words from the opening prompt. Press **Enter** to resume the first match, or use **Down** to browse first. **Ctrl+F** returns to search, **F5** refreshes, and **Esc** closes the picker.

CDESK reads up to 256 KiB per transcript under the active CLAUDE_CONFIG_DIR (default ~/.claude), indexing up to 50 sessions by file modification time. Sessions without a recognizable user prompt and working directory in that prefix are skipped. Search covers the displayed prompt and folder. Prompts are visible on screen. No index is saved.

Selecting a session closes the picker and runs [Claude Code](https://code.claude.com/docs/en/cli-reference) with `--resume` in the recorded directory. Only open trusted workspaces.

The header shows the active profile folder. On Windows, CDESK checks the first Claude batch launcher on PATH for a simple `set CLAUDE_CONFIG_DIR=...` assignment with an absolute path or `%USERPROFILE%`. Otherwise it uses the environment or the default folder. Conditional scripts may give inaccurate results. Check the header before resuming. Press F5 after switching profiles.

The list refreshes every ten seconds while the empty search box has focus. Refresh pauses while you type, browse or preview skins. Use **F5** in the picker for an immediate refresh.

## Library

Press **Enter** on a result to inspect its source, version and declared components. A listing may omit permissions and behavior. Review the extension itself before trusting it.

For skills and plugins press **F4** to open Library. Search personal skills, installed plugin names and locally cached marketplace listings for the selected Claude profile. Tab moves to the results. Esc returns to sessions. This offline browser does not install, execute or update extensions.

## Skins

Press **F2** in the picker. Preview Tokyo Night Storm (default), Forest, Ember or Paper with the arrow keys. **Enter** saves the skin name in `~/.cdesk/skin.txt`. **Esc** cancels and returns to your search. Skins affect the picker only.

## Picker shortcuts

Press **Ctrl+P** and search for a command. To remap picker actions, optionally create `~/.cdesk/shortcuts.toml` with entries such as

```toml
workstation = "f12"
skins = "f10"
```

Supported names are `history`, `flights`, `models`, `trees`, `review`, `workstation`, `terminals`, `accounts`, `messages`, `new`, `search`, `reload`, `skins`, `library` and `studio`. Choose unique keys from F1–F12 or Ctrl plus B, F, G, N, O, R, S or T. Restart the picker to load changes. Invalid mappings fall back to defaults. Screens such as the workstation retain their own controls.

## Workstation

Build the Windows host once with `cargo build --locked -p cdesk-daemon`. Press **F8** in the picker. Use the sidebar to open an existing host or press **F2** twice to open two independent Command Prompts. Press **F6** to see them side by side and **F7** to move keyboard focus. The active pane has a colored border. The line below it shows the host ID, state, program, profile and working directory.

| Inside F8 | Action |
| --- | --- |
| F1 | Launch a model in a tab |
| F2 / F3 | Start a shell / start Claude under the selected profile |
| F4 | Focus the list of hosts across all profiles |
| F5 | Cycle open tabs |
| F6 | Toggle a split with another tab, or choose a second host |
| F7 | Focus the other pane |
| F8 | Return to the picker and leave hosts running |
| F9 | Detach this tab and leave the process running |
| F10 | Hide or reveal the sidebar |
| Ctrl+O | Manage isolated Git worktrees |
| F12 | Toggle status details |

Click a tab to select it. A hidden tab stops polling and releases its viewer process after eight seconds. Returning reconnects to the running host. Very busy terminals can exceed the retained output buffer. Leaving the workstation releases all views, and the hosts remain available in F7 and F8. For an application that needs native terminal rendering, use F7. To verify split input and detachment with two disposable shells, run `.\.venv\Scripts\python scripts/check_workstation.py`.

## Studio (optional)

Press **F9** to watch Agent Studio workers from the last 24 hours. CDESK reads `~/Desktop/agent-studio/.runtime`, or the folder set by `path = '...'` in `~/.cdesk/studio.toml`. Without it the screen says so and nothing else changes. The list refreshes every two seconds. The right side shows the highlighted worker's task, prompt, recent activity and result. Below it are the last lines of that project's team channel.

If the studio records them (CONTROL.md v2), a line under the title shows total spend ("≈ $X API-equivalent", an estimate at list prices, not a bill), worker counts by state and how many workers wait for new instructions. Rows show per-worker spend. The detail pane adds a Budget line and Receipts: the last shell commands with a green ✓ for exit 0, red ✗ otherwise, ? when unknown, and the last line of output. A red banner appears for an hour after a budget limit paused work; press `r` on the worker or `R` to resume. Missing files are simply omitted.

| Inside F9 | Action |
| --- | --- |
| p / r | Pause / resume the highlighted worker |
| s | Stop it after a y/n confirmation |
| e | Type new instructions. Enter sends a redirect and Esc cancels |
| P / R | Pause / resume all workers except the Director |
| Enter | Open a department's host in F8 (Rust build) or show its host ID |
| Esc | Return to the picker |

Orders are appended to `.runtime/control.jsonl` and take effect at the worker's next tool call.

## Persistent terminals on Windows

Build the optional host once with `cargo build --locked -p cdesk-daemon` in the repo. Run `.\cdesk.cmd` and press **F7**. The usual picker shortcuts keep their original behavior outside this screen.

1. Inside F7, press **Ctrl+N** for a new persistent chat or **Ctrl+R** to resume the highlighted chat. Both use native `claude.exe` and the selected profile directory. Custom launcher commands are skipped.
2. Press **Ctrl+]** to leave a process running. Launch CDESK again, open F7 and press **Enter** on its ID. The list spans all profiles. Reconnecting preserves the original profile.
3. Exit the child normally. Press **Delete** on a finished entry to release its retained output. This cannot clear an active terminal or delete conversation files.

The host keeps 64 KiB of terminal bytes in memory. Replaying them may only partially reconstruct a full-screen application. A reboot ends sessions. Close hosts before updating their executable.

For an optional check with native Claude installed and no other CDESK hosts running, run `.\.venv\Scripts\python scripts/check_claude.py`. It opens F7 under a temporary profile, starts Claude at its welcome screen and detaches. Fresh pickers reconnect to the original host through F7 and F8 and verify a redraw after resizing. The script stops its test hosts. It sends no chat prompt and requires the English welcome screen.

## Developer setup

For a standalone terminal test, run the following in PowerShell from the repo after installing Rust and Windows C++ Build Tools.

```powershell
cargo build --locked -p cdesk-daemon
$hostExe = ".\target\debug\cdeskd.exe"
$session = & $hostExe start cmd.exe /d /q
& $hostExe attach $session
```

Type `set DEMO=hello` in the shell and press **Ctrl+]** to detach. Run `& $hostExe attach $session` again, then `echo %DEMO%` to see the retained value. Type `exit` in the shell, then run `& $hostExe clear $session` in PowerShell to release its retained output. Use `& $hostExe list --details` to find IDs. The separate `stop` command terminates a running process and discards the buffer.

Install stable Rust (MSVC), Visual Studio C++ Build Tools with the Windows SDK, and Python 3.13. From the repository root in PowerShell, run

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup.ps1
```

Setup runs Rust tests, builds the CLI, checks the example configuration, installs the client in a virtual environment and runs the UI test. Then launch the report with

```powershell
$report = & .\target\debug\cdesk.exe check .\config\default.toml
if ($LASTEXITCODE -eq 0) { & .\.venv\Scripts\python.exe -m cdesk @report }
```

Press **q** to quit. The report is a snapshot. Rerun the commands to refresh.

For your own directories, save a TOML file outside the repository and pass its path to `check`. Relative paths start at the configuration file's directory.

```toml
roots = ['C:\dev', 'D:\projects']
```

A missing directory or invalid configuration returns a nonzero exit code. No agent credentials are required.

[Roadmap](ROADMAP.md) · [Architecture](docs/ARCHITECTURE.md) · [Master plan](docs/PROJECT_SPEC.md)
The [Windows workflow](.github/workflows/windows.yml) builds on packaging changes and tests the archive on a separate runner with only Windows system tools on PATH.
