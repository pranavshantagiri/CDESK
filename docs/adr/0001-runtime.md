# 0001 / Separate process supervision

Accepted for Phase 2 under P05.

Closing the UI must leave an agent running. A local cdeskd process will own PTYs and their lifetimes. An in-process supervisor would tie cleanup to the UI. This decision requires authenticated local IPC and reconnect tests before runtime release.
