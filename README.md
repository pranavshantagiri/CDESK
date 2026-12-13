# CDESK

A Windows-first terminal workspace for coding agents, currently in Phase 0.

Today you can validate a set of local workspace directories and display the results in a Textual terminal view. The first product milestone is finding and resuming Claude Code sessions. Session indexing and process hosting are still planned.

## Run on Windows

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
