# 0007 / Optional embedded terminals

An interactive split view needs independent screen state for each host. Replaying escape codes directly into the parent console would mix those screens. The F8 workstation uses pyte to maintain a virtual screen per open tab and renders literal cells through Textual. The bridge reuses one subprocess per view and limits it to terminal I/O. Hidden tabs pause polling and catch up from retained output when shown.

Detaching releases the viewer. The host remains independent. A lagging view can lose old output after 64 KiB and a partial redraw may then be necessary. Native F7 attachment remains available for applications that need terminal sequences the embedded emulator cannot interpret.
