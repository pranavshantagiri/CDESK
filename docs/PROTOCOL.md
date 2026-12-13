# Local terminal protocol v1

Embedded panes start one `cdeskd bridge ID` process per viewer. Its standard streams carry the same length-prefixed frames as the pipe, with the version prefix supplied by the bridge. Only read, resize and input are accepted. Closing stdin detaches the viewer.

On Windows a host listens at `\\.\pipe\cdesk-v1-<pid>`. The server rejects remote clients and creates one owner-restricted instance. The client checks the server process ID and executable path. Use the same cdeskd binary for both sides. A host handles one request per connection, then disconnects. No client needs to remain connected.

Both directions use a four-byte unsigned little-endian length followed by that many bytes. Requests begin with ASCII `CDESK/1 ` followed by up to 4096 bytes. The first response byte is 0 for success or 1 for an error message. Reply frames are limited to 96 KiB.

| Request | Successful payload |
| --- | --- |
| `status` | `running` or `exit=N` followed by LF |
| `details` | Status, executable name, profile folder and initial directory, tab-separated with a final LF |
| `clear` | Empty, then shutdown only if the child has exited |
| `read N` | ASCII `START NEXT STATUS`, LF, then raw terminal bytes |
| `input ` plus bytes | Empty |
| `resize ROWS COLS` | Empty |
| `stop` | Empty, then host shutdown |

Offsets count bytes since startup. A request before the oldest retained byte returns the oldest available offset. A request past the end returns the current end. No raw terminal data is written to disk by CDESK. The child application controls its own files.

Starting a session is a local process launch, outside the wire protocol. The start command waits for a status response before printing the host PID. Attach sends terminal input and resizes, polls incremental output and consumes Ctrl+] locally. Clients can disconnect without sending stop. Multiple writers are possible, so use a single interactive viewer per session.
