# Models in the terminal

## Open a client inside CDESK

On the development branch, click **Agent / Model** at the bottom of Home or press **Alt+M**. Choose a Claude profile, OpenCode, Codex or Ollama. Use Enter or Right to see model choices, Tab for a custom ID and Esc to go back. Enter on a model opens a workstation tab in the current folder. Profiles come from existing Claude configuration directories. OpenCode and Codex use their own client sign-ins. Codex suggestions come from a local model cache and may be stale. Ollama discovery runs only when you press F5 on its model page.

Use **Alt+M** again to start another tab or return to an open one. The tab label describes the launch request. It cannot track changes made inside the client. Detaching loses that label. For a running agent, choose **Insert** at an empty prompt. Check the resulting command and press Enter yourself. This opens the [Claude Code model picker](https://code.claude.com/docs/en/model-config), [Codex model menu](https://developers.openai.com/codex/cli/slash-commands/) or [OpenCode model selector](https://opencode.ai/docs/cli/providers). Commands depend on the installed version. A new account or client starts a separate conversation. F5 cycles tabs, F9 detaches, and Ctrl+Delete followed by Y ends a host.

## Start in CDESK

Press F1, choose with arrows and press Enter. Ctrl+] detaches a persistent terminal. F7 reconnects. Within F8 use F1 to open a tab. Launches use the directory where CDESK started. Tab to the input for a custom ID such as `opencode:provider/model`, `codex:model`, `claude:model` or `ollama:model`. Use native Windows executables on PATH. The standard OpenCode npm wrapper layout also works.

The two local chat presets use [Qwen2.5 Coder](https://ollama.com/library/qwen2.5-coder:0.5b) and [Qwen3](https://ollama.com/library/qwen3:0.6b). These small models suit snippets and short questions. Install Ollama and select a preset to download on first use, or preload both before going offline.

```powershell
ollama pull qwen2.5-coder:0.5b
ollama pull qwen3:0.6b
```

CDESK requests a one-minute keepalive on the local Ollama server. Custom cloud tags may still send data remotely. The ZIP contains no weights or credentials.

## Find installed Ollama models

Press F1 then F5. CDESK checks the local Ollama server on 127.0.0.1 port 11434 for models with completion support. Installed chat models appear first, followed by the other presets. Use F5 again after adding a model. If discovery fails, start Ollama or enter an ID manually. Scanning does not download weights or start inference.

## Choose a provider

With OpenCode installed, open a shell in CDESK (F8, then F2), switch to a trusted project and run `opencode`. Use `/connect` to add a provider such as OpenAI, Anthropic or Google. Use `/models` to select a model for the session. OpenCode manages its own accounts. The Claude profile selected in CDESK does not establish the account for every provider.

The [provider menu](https://opencode.ai/docs/cli/providers/) and [model list](https://opencode.ai/docs/models/) depend on the project, installed version, credentials and enabled integrations. A custom OpenAI-compatible endpoint can broaden coverage. Tool calling, context limits and available modalities vary.

## Free hosted choices

Examples in the [OpenCode catalog and privacy notes](https://opencode.ai/docs/console/models/) on December 17, 2026 include `opencode/big-pickle`, `opencode/deepseek-v4.1-flash-free` and `opencode/mimo-v2.6-flash-free`. Check the current listing before sending a prompt. Offers can expire, have quotas or vary by region. If an entry disappears, choose another explicitly.

Hosted models process prompts and any included project context remotely. Retention and training policies vary by model. A preset stores a model ID only. It provides no offline weights or guarantee of continued free access.

## Local inference

With Ollama and OpenCode installed, run [`ollama launch opencode`](https://docs.ollama.com/integrations/opencode) and select a local model that fits the machine. Model downloads consume disk space. Context length and active models affect memory usage. Verify the endpoint and any external tools before handling sensitive source.

## Resource budget

Keep the picker independent of model servers. Start clients only on explicit selection, let the provider handle authentication and avoid background catalog polling. OpenCode's [CLI guide](https://opencode.ai/docs/cli) describes its shared service and the optional `opencode mini` interface. Check `opencode mini --help` for installed-version support.

Measure the picker, host, agent service and inference process separately, then compare total working set and idle CPU for identical projects, models and session counts. A lighter interface alone cannot establish a lower total resource cost.
