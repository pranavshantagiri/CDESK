# CDESK

**A Windows terminal workspace for Claude Code, Codex, OpenCode and Ollama.**

Keep a coding agent running while you open a shell, review a diff or start a second agent. Split two tabs to compare their work. Detach when you leave and reconnect to the running process later.

[Download Early Alpha 2](https://github.com/pranavshantagiri/CDESK/releases/tag/v0.3.0-alpha.2)  /  [Development branch](https://github.com/pranavshantagiri/CDESK/tree/codex/early-alpha)  /  [User guide](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/docs/GUIDE.md)  /  [Progress](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/docs/PROGRESS.md)

![CDESK Home in Neon Tokyo with project actions and a recent project list](docs/tokyo.svg)

*Development preview with example projects. The published ZIP has the earlier interface.*

## Where to start

| If you want to | Choose |
| --- | --- |
| Try the workstation without developer tools | **Early Alpha 2** for Windows x64. Press **F8**, then **F2** for a shell or **F3** for Claude. |
| Use the new project picker, account and model menu, Git worktrees and Flight Recorder | **[Development build](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/docs/GUIDE.md#development-install-with-uv)** from `codex/early-alpha`. |
| Try CDESK without an AI account | Start with a shell. For local chat, install Ollama and use **F1**, then **F5** to scan installed models. |

The default branch keeps the [earlier source setup](docs/MAIN.md). For the interface shown above, use the development build.

## Install on Windows x64

**With Scoop**, run the following in PowerShell to install the published preview and open the current folder.

```powershell
scoop install https://raw.githubusercontent.com/pranavshantagiri/CDESK/codex/early-alpha/cdesk.json
cdesk
```

Close CDESK and run `scoop update cdesk` when a newer version is in the [manifest](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/cdesk.json). The first stable upgrade is [awaiting verification](https://github.com/pranavshantagiri/CDESK/milestone/1).

**Without a package manager**, download the [Windows ZIP and SHA256SUMS.txt](https://github.com/pranavshantagiri/CDESK/releases/tag/v0.3.0-alpha.2). Compare the ZIP's SHA-256 with the checksum file. Extract the entire archive and open `cdesk-ui/cdesk-ui.exe`. The portable ZIP leaves your PATH alone.

## Run two agents side by side

In the **development build**, choose **Open folder**, **Recent projects** or **GitHub repo**. GitHub cloning is optional and uses the installed GitHub CLI.

1. Press **Alt+M** or click **Agent** at the bottom. Choose a Claude profile, then a model. The client opens inside CDESK.
2. Press **Alt+M** again. Choose another profile or client. The first tab stays running.
3. Press **F6** to split the tabs and **F7** to move focus. Use separate [Git worktrees](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/docs/GUIDE.md#parallel-work-in-git) if both agents will edit files.
4. Press **F9** inside the workstation to detach. To end a process, press **Ctrl+Delete** and confirm with **Y**.

![The bottom model menu showing Claude model choices](docs/agent-menu.svg)

Each Claude profile needs its own sign-in. CDESK selects the configuration folder for each child process. Codex and OpenCode manage their own accounts. A new tab starts a separate session. To change models in the same conversation, use the [client's model command](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/docs/MODELS.md#open-a-client-inside-cdesk) at an empty prompt.

## Add a provider

In the development build, press **Alt+P** on Home or in a terminal. Press **F5** to browse models reported by OpenCode, choose **FreeLLMAPI** or **Neon AI Gateway**, or press **A** for another OpenAI-compatible service. [Set up a provider](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/docs/MODELS.md#add-a-provider) with a model ID and an environment variable name. Keep actual keys out of the form.

![Provider picker with built-in setup options](docs/providers.svg)

## Find your way around

These shortcuts describe the development build. Early Alpha 2 has a smaller set of controls.

| From Home | Action |
| --- | --- |
| **F1** | Launch a client or scan local models with F5 |
| **F2** | Preview skins with the arrows. C enables color when the terminal requests monochrome. |
| **F3** | Browse accounts and conversation sources |
| **F7** / **F8** | Reconnect to a host or enter the tabbed workstation |
| **Alt+H** | Hide or show the project bar or workstation tabs |
| **Alt+I** | Toggle project details on Home at 80 columns or more |
| **Ctrl+P** | Find a command by name |
| **Ctrl+T** | Record a foreground run and inspect its [timeline](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/docs/FLIGHT_RECORDER.md) in the development build |

**Local by default.** CDESK requires no account of its own. Clients run with your permissions and may send project data to their providers or incur charges. Review the [model and privacy guide](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/docs/MODELS.md) before opening sensitive work. Agent CLIs, subscriptions and model weights are separate.

[Forest preview](docs/forest.svg)  /  [Build and test](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/docs/GUIDE.md#developer-setup)  /  [Performance reports](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/docs/PERFORMANCE.md)  /  [Roadmap](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/ROADMAP.md)  /  [Report a bug](https://github.com/pranavshantagiri/CDESK/issues/new)
