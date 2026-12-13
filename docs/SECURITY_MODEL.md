# Trust boundaries

Only launch trusted programs and only attach to known terminals. Terminal output includes control sequences. Any process with access to a host pipe can read the last 64 KiB, send input or terminate that session. Other programs running as the Windows user are inside this trust boundary. Keep CDESK unelevated. Windows profile folder selection alone does not sandbox agent code.

The client uses identification-level pipe access, checks the server PID and matches the current executable path. The server requests an owner-only ACL and rejects network clients. These controls have not undergone an independent security audit.

Treat configuration as trusted local input. Directory checks may access network shares if configured. Use synthetic paths and transcripts in tests. Keep account tokens, logs and conversation history out of Git. Future adapters must read original sessions without editing them.
