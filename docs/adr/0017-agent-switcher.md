# 0017. Embedded agents and the bottom selector

## Context

The tester wants Claude inside CDESK, with a bottom menu that lists real local profiles and clients and a second level for model selection. The visual request pairs a black Tokyo background with neon accents and a translucent ASCII skyline. Apply the same background treatment to the other skins.

## Decision

Keep the existing quick launch routes. Add a mouse and keyboard menu on Home and inside the workstation. Profile rows come from local Claude discovery. Other clients retain their own sign-in state. Launch each choice in an independent host. Switching to an existing tab preserves its process and inputs. An explicit action may insert the native model command in the current client without pressing Enter. Display the requested model as launch metadata because the client can change it later.

## Alternatives and consequences

Rewriting shared account configuration would affect unrelated sessions. A universal mid-conversation provider swap would require converting private transcripts and incompatible tool state. Neither is necessary for independent tabs. Keep launch labels in memory and mark unavailable details honestly on reconnect. Draw low-contrast scenery by mixing palette colors with the background only in unoccupied UI cells. No alpha-capable terminal, animation, per-frame work or interference with terminal output is required.
