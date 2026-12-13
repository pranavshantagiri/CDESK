# 0006 / Run one Windows host per terminal

The terminal must keep its account, working directory and ConPTY when a viewer exits. The terminal owner therefore lives in a hidden cdeskd process started on demand. A new viewer locates the host through a named pipe and asks for output after its last byte offset.

A single machine-wide service would require a shared registry and more account routing. One process per session keeps launch environments separate and lets a failed host affect only one terminal. The tradeoff is process overhead and the need to stop finished hosts explicitly. The v1 host keeps exit status and bounded output until stopped. It has no restart or reboot recovery.

Windows controls access through the local pipe owner ACL. Profile switching is an application convenience within a Windows account. It does not isolate untrusted programs running as that user. See [the protocol](../PROTOCOL.md).
