# 0010. Launch installed clients on demand

## Context
Providers change catalogs, sign-in flows and pricing independently. The picker must stay usable without an account or inference service.

## Alternatives
Embedding provider SDKs adds credential management and update work. Bundling weights increases every download. Running a shared server adds idle cost.

## Decision and consequences
Pass validated IDs as arguments to native programs in the existing Rust terminal host. Keep the Textual picker offline by default. An explicit F5 scan reads loopback Ollama tags and capabilities in a worker. This avoids startup polling and excludes embedding-only models. Older servers without capability metadata require manual model IDs. Clients own credentials and model availability. Small Ollama presets download on selection and request a short keepalive. Users install their chosen clients separately. Cross-provider history, tool support and authentication remain client-specific.
