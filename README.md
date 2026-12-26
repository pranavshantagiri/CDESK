# CDESK

Run Claude Code, Codex, OpenCode and local Ollama models in one Windows terminal, and keep them running after you close it.

![CDESK Home in the Neon Tokyo skin, with recent projects](docs/tokyo.svg)

Start an agent, split the screen, start another one next to it. Detach, go do something else, and come back to the same running process.

**Early Alpha 4.** It works, but it's a preview. Some local tests of the portable version [lose their host on shutdown](https://github.com/pranavshantagiri/CDESK/issues/7).

## Install

With [Scoop](https://scoop.sh), in PowerShell:

```powershell
scoop install https://raw.githubusercontent.com/pranavshantagiri/CDESK/codex/early-alpha/cdesk.json
cdesk
```

Or [download the ZIP](https://github.com/pranavshantagiri/CDESK/releases/tag/v0.3.0-alpha.4), extract all of it and open `cdesk-ui/cdesk-ui.exe`. There's a `SHA256SUMS.txt` beside it if you want to check the file.

You don't need an account for CDESK itself. The agents use the logins you already have, and Ollama needs none.

## Two agents side by side

1. **Alt+1** opens a folder, **Alt+2** a recent project, **Alt+3** a GitHub repo.
2. **Alt+M** picks an agent and a model. Press it again for a second one.
3. **F6** splits the screen and **F7** moves between the two.
4. **F9** detaches and leaves everything running. To really end one, press **Ctrl+Delete**, then **Y**.

If both will edit files, give each its own [Git worktree](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/docs/GUIDE.md#parallel-work-in-git), or they'll overwrite each other.

![Choosing a Claude model from the menu at the bottom](docs/agent-menu.svg)

## Other keys

| Key | Does |
| --- | --- |
| **F1** | Start a client. **F5** there looks for Ollama models |
| **F2** | Change the skin. There's a [forest](docs/forest.svg) one too |
| **F7** / **F8** | On Home: reconnect to something running, or open the tabs |
| **Alt+P** | Add another provider, by model ID and the *name* of an environment variable. Never paste the key itself |
| **Ctrl+P** | Find any command |
| **Ctrl+T** | Record a run and look back through it |

## Before you use it on something private

Agents run with your permissions and may send your code to their own company, or cost money. CDESK can't limit that. The [model and privacy guide](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/docs/MODELS.md) has the details.

## Code

New work is on the [`codex/early-alpha`](https://github.com/pranavshantagiri/CDESK/tree/codex/early-alpha) branch. This one keeps the [earlier version](docs/MAIN.md).

[Guide](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/docs/GUIDE.md) · [progress](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/docs/PROGRESS.md) · [roadmap](https://github.com/pranavshantagiri/CDESK/blob/codex/early-alpha/ROADMAP.md) · [report a bug](https://github.com/pranavshantagiri/CDESK/issues/new)
