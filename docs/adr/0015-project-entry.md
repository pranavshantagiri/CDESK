# 0015. Project selection on the front page

## Context and design request

On 2026-12-22 the user requested two or three prominent buttons to choose a local folder, project or GitHub repository before working with an agent. Treat this as a first-use priority before Phase 6.

## Decision

Provide three large clickable actions with keyboard equivalents above the existing search. Open folder accepts a trusted local directory, Recent projects reopens previously chosen folders, and GitHub lets the user choose a repository. GitHub project means a code repository here. Preserve the current directory when a dialog is cancelled. Display the chosen location and keep controls usable on narrow terminals.

## Alternatives and consequences

A mandatory setup wizard would delay existing keyboard workflows. A startup scan of GitHub would add latency and require credentials for a local task. Use the installed GitHub CLI only on request. Ask for a new destination before cloning. Never launch repository code automatically. Keep a short local folder history separate from agent transcripts. GitHub Projects planning boards are outside this change.
