# 0018. Compact project navigation and provider access

## Context

The user found the illustrated picker oversized, with too much decoration and too many permanent panels. Keep the project choices but retire the large drawings, flower borders and full-width dividers. Reduce decoration to a tiny accent beside input. The follow-up asks for a provider directory and a way to add endpoints.

## Decision and alternatives

[ASCII Motion](https://github.com/CameronFoxly/Ascii-Motion) supports layered glyph art, palettes and CLI exports. Use a few cells of static, individually colored text in Textual. Animated layers would add redraws and distract from client output. Keep the home preview hidden until requested. Collapse the project row when a folder is chosen. Keep panel toggles accessible by mouse and keyboard. Keep client output untouched.

Use OpenCode for provider connections. Make custom endpoints explicit, keep credentials out of saved definitions and never scan remote services on startup. Provider catalogs and model entitlements vary. No new service is required for local shells.
