# 0021. Research before implementation and preserve the original gates

## Context

The proposed developer workflows overlap existing milestones. Replacing Phase 6 with file search would drop session lineage. Adding features to hardening would make the stable release harder to validate. Current users need a small default surface and no mandatory tool installation.

## Decision

Use the master plan for scope, the roadmap for acceptance and the two linked research inventories for candidate selection. Map related functionality to the existing phases. Keep Phases 9 and 10 for hardening and release. Schedule independent utilities, remote workflows and extensions after the stable core. Keep only actions for available capabilities in the main palette. Offer setup guidance through the optional library.

For each feature, document the user task, study upstream architecture and local code, test the smallest viable reuse option and revisit the choice against failure cases before implementing. Reopen the decision if a probe contradicts documentation. Record untested claims as proposals.

## Alternatives and consequences

Bundling every tool would increase distribution size, support work and licensing obligations. Building replacements would duplicate mature interfaces. Prefer native clients for their own accounts and operations. CDESK owns coordination, previews, permission boundaries and cross-client state. Optional integrations require version detection, offline and missing-tool tests, and a clear fallback. The plan does not authorize network calls, external publication or changes to user credentials.
