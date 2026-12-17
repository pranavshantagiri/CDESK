# 0007 / Optional embedded terminals

An interactive split view needs independent screen state for each host. Replaying escape codes directly into the parent console would mix those screens. The F8 workstation uses pyte to maintain a virtual screen per open tab and renders literal cells through Textual. The bridge reuses one subprocess per view and limits it to terminal I/O. Hidden tabs pause polling and catch up from retained output when shown.

## Phase 3 and 4 performance review

Keeping a bridge alive for every open tab costs about 5 MiB per viewer on the measured system. Closing immediately slows frequent tab switches. After eight seconds hidden, the viewer releases its local bridge and cached row styles while preserving the emulator and byte offset. Showing the tab opens a fresh bridge. Only changed rows and rows whose cursor or width changed are rebuilt. Resize and truncated history invalidate the rendered rows. A cold tab switch can now include bridge startup time. The child process and shell state remain in the host.

Detaching releases the viewer. The host remains independent. A lagging view can lose old output after 64 KiB and a partial redraw may then be necessary. Native F7 attachment remains available for applications that need terminal sequences the embedded emulator cannot interpret.
