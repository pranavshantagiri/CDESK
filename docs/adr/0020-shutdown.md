# 0020. Diagnose terminal shutdown before changing the protocol

The released Windows ZIP sometimes reports error 2 during stop. The same build passed on a clean runner. A stop exception in the verifier can hide a previous failed status, resize or read. The UI also waits five seconds for a stop while the Rust transport allows three seconds each for a busy connection and a response.

[Microsoft's client example](https://learn.microsoft.com/en-us/windows/win32/ipc/named-pipe-client) distinguishes a busy pipe from other open errors. [DisconnectNamedPipe](https://learn.microsoft.com/en-us/windows/win32/api/namedpipeapi/nf-namedpipeapi-disconnectnamedpipe) can discard unread data. Neither fact establishes the cause here.

Keep busy handling, process verification and bounded disconnect. Mark connection, write and reply errors separately. Never replay a destructive stop or convert a missing host to success. Preserve primary errors with [exception notes](https://docs.python.org/3/library/exceptions.html#BaseException.add_note). Allow more time only for an explicit stop and show pending feedback. This improves diagnosis while retaining the wire format. The acknowledgement and process teardown can occur at different times.
