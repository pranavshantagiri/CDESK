# Architecture

The experimental Rust cdesk-runtime crate owns a pseudoterminal and a bounded output buffer. It currently runs in tests independently of the picker. See [ADR 0005](adr/0005-terminal.md).

The Rust CLI reads an explicit configuration file and checks workspace directories. The Python client is independently installable. Neither component owns long-running processes yet.

[ADR 0001](adr/0001-runtime.md) defines the future supervision boundary. See section 04 of the [specification](PROJECT_SPEC.md) for the target design.
The Python client currently reads recent Claude session headers through sessions.py and exits before launching Claude Code. Discovery is read-only and has no persistent cache.
