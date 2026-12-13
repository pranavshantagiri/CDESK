# Architecture

The Rust cdesk-runtime crate owns a pseudoterminal and a 64 KiB output buffer. A separate cdeskd process owns each persistent terminal. Clients query, resize and attach through a Windows named pipe. See [ADR 0005](adr/0005-terminal.md), [ADR 0006](adr/0006-local-hosts.md) and [protocol v1](PROTOCOL.md).

The Rust cdesk CLI reads an explicit configuration file and checks workspace directories. The Python client is independently installable.

[ADR 0001](adr/0001-runtime.md) defines the supervision boundary. See section 04 of the [specification](PROJECT_SPEC.md) for the target design.
The Python client currently reads recent Claude session headers through sessions.py and exits before launching Claude Code. Discovery is read-only and has no persistent cache.

The optional F7 path uses the project virtual environment to locate the built Rust host. Persistent launches use the native executable and set the selected profile on the child. Reattaching uses only the existing host ID. The ordinary Enter and Ctrl+N paths continue to work without Rust.
