# CDESK

Find a recent Claude Code conversation and reopen it in its original folder.

## Try it on Windows

From the repository root with Python 3.11+ and Claude Code on PATH, run

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install ./clients/textual
.\cdesk.cmd
```

After setup, just run `.\cdesk.cmd`. Type a project name or words from the opening prompt. Press **Enter** to resume the first match, or use **Down** to browse first. **Ctrl+F** returns to search, **F5** refreshes, and **Esc** closes the picker.

CDESK reads up to 256 KiB per transcript under the active CLAUDE_CONFIG_DIR (default ~/.claude), showing up to 50 sessions by file modification time. Sessions without a recognizable user prompt and working directory in that prefix are skipped. Search covers the displayed prompt and folder. Prompts are visible on screen. No index is saved.

Selecting a session closes the picker and runs [Claude Code](https://code.claude.com/docs/en/cli-reference) with `--resume` in the recorded directory. Only open trusted workspaces.

The header shows the active profile folder. On Windows, CDESK checks the first Claude batch launcher on PATH for a simple `set CLAUDE_CONFIG_DIR=...` assignment with an absolute path or `%USERPROFILE%`. Otherwise it uses the environment or the default folder. Conditional scripts may give inaccurate results. Check the header before resuming. Press F5 after switching profiles.

The list refreshes every ten seconds while the empty search box has focus. Refresh pauses while you type, browse or preview skins. Use **F5** in the picker for an immediate refresh.

## Skins

Press **F2** in the picker. Preview Tokyo Night Storm (default), Forest, Ember or Paper with the arrow keys. **Enter** saves the skin name in `~/.cdesk/skin.txt`. **Esc** cancels and returns to your search. Skins affect the picker only.

## Developer setup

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
The Windows Actions workflow is staged in scripts/windows.yml.example. To enable CI, publish it as .github/workflows/windows.yml with workflow permissions.
