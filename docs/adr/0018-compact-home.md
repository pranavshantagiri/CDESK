# 0018. Compact project navigation and provider access

## Context

The user found the illustrated picker oversized, with too much decoration and too many permanent panels. Keep the project choices but retire the large drawings, flower borders and full-width dividers. Reduce decoration to a tiny accent beside input. The follow-up asks for a provider directory and a way to add endpoints.

## Decision and alternatives

[ASCII Motion](https://github.com/CameronFoxly/Ascii-Motion) supports layered glyph art, palettes and CLI exports. Use a few cells of static, individually colored text in Textual. Animated layers would add redraws and distract from client output. Keep the home preview hidden until requested. Collapse the project row when a folder is chosen. Keep panel toggles accessible by mouse and keyboard. Keep client output untouched.

Use OpenCode for provider connections. Make custom endpoints explicit, keep credentials out of saved definitions and never scan remote services on startup. Provider catalogs and model entitlements vary. No new service is required for local shells.

## Consequences

Alt+P is shared by Home and the workstation. F5 runs the installed CLI on demand. The confirmed FreeLLMAPI and Neon AI Gateway templates support chat completions. Users can save one model per name or choose another OpenAI-compatible endpoint. Launching with an inline config isolates provider selections and avoids editing global OpenCode settings. Existing inline config blocks this path to avoid discarding custom settings. OpenCode owns sign-in and model availability. Applications with a different API require their own adapter. The small mark supersedes the illustrated scenes in the earlier design review.
