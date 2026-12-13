# 0005 / Separate terminal ownership from viewers

Phase 2 requires a child process to keep running when its viewer disconnects. A viewer-owned terminal would tie the two lifetimes together.

Use portable-pty with ConPTY on Windows. A runtime owner holds the input stream and child handle. A dedicated reader drains output into a 64 KiB ring buffer in memory. Dropping the final viewer leaves the runtime intact. Dropping the owner stops the child.

Snapshots contain raw bytes and may start mid-sequence. They are unsuitable as a complete terminal emulator or permanent transcript. A later daemon must restrict access to authorized clients before exposing snapshots across process boundaries.
