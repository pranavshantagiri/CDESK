# Architecture

The Rust CLI reads an explicit configuration file and checks workspace directories. The Python client is independently installable. Neither component owns long-running processes yet.

[ADR 0001](adr/0001-runtime.md) defines the future supervision boundary. See section 04 of the [specification](PROJECT_SPEC.md) for the target design.
