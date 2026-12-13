use portable_pty::{Child, CommandBuilder, MasterPty, PtySize, native_pty_system};
use std::{
    collections::VecDeque,
    io::{Read, Write},
    sync::{Arc, Mutex},
    thread,
};

const CAPACITY: usize = 64 * 1024;

#[derive(Default)]
struct History {
    bytes: VecDeque<u8>,
    next: u64,
}

impl History {
    fn append(&mut self, bytes: &[u8]) {
        self.next += bytes.len() as u64;
        let tail = &bytes[bytes.len().saturating_sub(CAPACITY)..];
        let discard = (self.bytes.len() + tail.len()).saturating_sub(CAPACITY);
        self.bytes.drain(..discard);
        self.bytes.extend(tail);
    }
}

/// Absolute offsets identify bytes even after old history has been evicted.
pub struct Output {
    pub start: u64,
    pub next: u64,
    pub bytes: Vec<u8>,
}

/// A viewer can disconnect while the runtime continues draining terminal output.
#[derive(Clone)]
pub struct Viewer(Arc<Mutex<History>>);

impl Viewer {
    pub fn snapshot(&self) -> Vec<u8> {
        self.read_since(0).bytes
    }

    /// A start greater than the requested offset indicates a gap in scrollback.
    pub fn read_since(&self, offset: u64) -> Output {
        let history = self.0.lock().unwrap();
        let first = history.next - history.bytes.len() as u64;
        let start = offset.clamp(first, history.next);
        Output {
            start,
            next: history.next,
            bytes: history
                .bytes
                .range((start - first) as usize..)
                .copied()
                .collect(),
        }
    }
}

type Input = Arc<Mutex<Box<dyn Write + Send>>>;

fn send(input: &Input, bytes: &[u8]) -> std::io::Result<()> {
    let mut writer = input.lock().unwrap();
    writer.write_all(bytes)?;
    writer.flush()
}

/// Handle only ConPTY's initial query. Later terminal control sequences belong
/// to the viewer. A slow startup must not lose the query after spawn returns.
fn drain(mut output: impl Read, sink: Viewer, mut probing: bool, mut startup: impl FnMut(bool)) {
    let mut buf = [0; 4096];
    let mut initial = Vec::new();
    let query = b"\x1b[6n";
    loop {
        let n = match output.read(&mut buf) {
            Err(error) if error.kind() == std::io::ErrorKind::Interrupted => continue,
            Err(_) | Ok(0) => break,
            Ok(n) => n,
        };
        if probing {
            initial.extend_from_slice(&buf[..n]);
            if initial.len() < query.len() && query.starts_with(&initial) {
                continue;
            }
            probing = false;
            startup(initial.starts_with(query));
            sink.0
                .lock()
                .unwrap()
                .append(initial.strip_prefix(query).unwrap_or(&initial));
        } else {
            sink.0.lock().unwrap().append(&buf[..n]);
        }
    }
    if probing {
        sink.0.lock().unwrap().append(&initial);
    }
}

pub struct Terminal {
    child: Box<dyn Child + Send + Sync>,
    input: Input,
    master: Box<dyn MasterPty + Send>,
    history: Viewer,
}

fn size(rows: u16, cols: u16) -> anyhow::Result<PtySize> {
    anyhow::ensure!(
        (1..=32767).contains(&rows) && (1..=32767).contains(&cols),
        "invalid terminal size"
    );
    Ok(PtySize {
        rows,
        cols,
        pixel_width: 0,
        pixel_height: 0,
    })
}

impl Terminal {
    pub fn spawn(command: CommandBuilder, rows: u16, cols: u16) -> anyhow::Result<Self> {
        let pair = native_pty_system().openpty(size(rows, cols)?)?;
        let output = pair.master.try_clone_reader()?;
        let input = Arc::new(Mutex::new(pair.master.take_writer()?));
        let reply = Arc::downgrade(&input);
        let history = Viewer(Arc::default());
        let sink = history.clone();
        let (startup, ready) = std::sync::mpsc::channel();
        thread::Builder::new()
            .name("cdesk-output".into())
            .spawn(move || {
                drain(output, sink, cfg!(windows), |needs_cursor| {
                    let mut result = Ok(());
                    if needs_cursor && let Some(writer) = reply.upgrade() {
                        result = send(&writer, b"\x1b[1;1R");
                    }
                    let _ = startup.send(result);
                });
            })?;
        let child = pair.slave.spawn_command(command)?;
        let terminal = Self {
            child,
            input,
            master: pair.master,
            history,
        };
        // ConPTY can request a cursor position before the first viewer exists.
        if cfg!(windows)
            && let Ok(result) = ready.recv_timeout(std::time::Duration::from_secs(2))
        {
            result?;
        }
        Ok(terminal)
    }

    pub fn attach(&self) -> Viewer {
        self.history.clone()
    }

    pub fn send(&mut self, bytes: &[u8]) -> std::io::Result<()> {
        send(&self.input, bytes)
    }

    pub fn process_id(&self) -> Option<u32> {
        self.child.process_id()
    }

    pub fn resize(&self, rows: u16, cols: u16) -> anyhow::Result<()> {
        self.master.resize(size(rows, cols)?)
    }

    pub fn exit_code(&mut self) -> std::io::Result<Option<u32>> {
        Ok(self.child.try_wait()?.map(|status| status.exit_code()))
    }
}

impl Drop for Terminal {
    fn drop(&mut self) {
        if matches!(self.child.try_wait(), Ok(None)) && self.child.kill().is_ok() {
            let _ = self.child.wait();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn viewer_resumes_from_offsets_and_reports_eviction() {
        let view = Viewer(Arc::default());
        view.0.lock().unwrap().append(b"first");
        let cursor = view.read_since(0).next;
        view.0.lock().unwrap().append(b"second");
        assert_eq!(view.read_since(cursor).bytes, b"second");
        assert!(view.read_since(u64::MAX).bytes.is_empty());
        view.0.lock().unwrap().append(&vec![0; CAPACITY + 1]);
        let output = view.read_since(cursor);
        assert_eq!(output.start, 12);
        assert_eq!(output.next, 12 + CAPACITY as u64);
        assert_eq!(output.bytes.len(), CAPACITY);
    }

    #[test]
    fn fragmented_startup_query_is_answered_only_once() {
        let view = Viewer(Arc::default());
        let reader = b"\x1b[".as_slice().chain(b"6nhello\x1b[6n".as_slice());
        let mut requests = Vec::new();
        drain(reader, view.clone(), true, |requested| {
            requests.push(requested)
        });
        assert_eq!(requests, [true]);
        assert_eq!(view.snapshot(), b"hello\x1b[6n");
        drain(b"\x1b[".as_slice(), view.clone(), true, |_| panic!());
        assert_eq!(view.snapshot(), b"hello\x1b[6n\x1b[");
    }

    #[cfg(windows)]
    #[test]
    fn simultaneous_shells_keep_separate_profiles_and_output() -> anyhow::Result<()> {
        use std::time::{Duration, Instant};
        let start = |profile: &str| {
            let mut command = CommandBuilder::new("cmd.exe");
            command.args(["/d", "/q"]);
            command.env("CLAUDE_CONFIG_DIR", profile);
            Terminal::spawn(command, 24, 80)
        };
        let parent = std::env::var_os("CLAUDE_CONFIG_DIR");
        let mut a = start("fixture-account-alpha")?;
        let mut b = start("fixture-account-beta")?;
        assert_ne!(a.process_id(), b.process_id());
        a.send(b"echo %CLAUDE_CONFIG_DIR%\r")?;
        b.send(b"echo %CLAUDE_CONFIG_DIR%\r")?;
        let deadline = Instant::now() + Duration::from_secs(10);
        let wait_for = |view: Viewer, expected: &str, forbidden: &str| -> anyhow::Result<()> {
            loop {
                let snapshot = view.snapshot();
                let text = String::from_utf8_lossy(&snapshot);
                assert!(!text.contains(forbidden));
                if text.contains(expected) {
                    return Ok(());
                }
                anyhow::ensure!(Instant::now() < deadline, "missing profile output");
                thread::sleep(Duration::from_millis(30));
            }
        };
        wait_for(a.attach(), "fixture-account-alpha", "fixture-account-beta")?;
        wait_for(b.attach(), "fixture-account-beta", "fixture-account-alpha")?;
        drop(a);
        b.send(b"echo still-%CLAUDE_CONFIG_DIR%\r")?;
        wait_for(
            b.attach(),
            "still-fixture-account-beta",
            "fixture-account-alpha",
        )?;
        assert_eq!(std::env::var_os("CLAUDE_CONFIG_DIR"), parent);
        Ok(())
    }

    #[test]
    fn bound_history_and_reject_invalid_dimensions() {
        let mut history = History::default();
        history.append(&vec![1; CAPACITY]);
        history.append(b"end");
        assert_eq!(history.bytes.len(), CAPACITY);
        assert!(history.bytes.make_contiguous().ends_with(b"end"));
        assert!(size(0, 80).is_err());
        assert!(size(24, u16::MAX).is_err());
    }

    #[cfg(windows)]
    #[test]
    fn conpty_keeps_running_without_a_viewer() -> anyhow::Result<()> {
        use std::time::{Duration, Instant};
        let mut command = CommandBuilder::new("cmd.exe");
        command.args(["/d", "/q"]);
        command.env("CDESK_FIXTURE", "reconnected-719");
        let mut terminal = Terminal::spawn(command, 24, 80)?;
        drop(terminal.attach());
        terminal.resize(32, 100)?;
        terminal.send(b"echo %CDESK_FIXTURE%\r")?;
        let deadline = Instant::now() + Duration::from_secs(10);
        let view = terminal.attach();
        while !String::from_utf8_lossy(&view.snapshot()).contains("reconnected-719") {
            anyhow::ensure!(
                Instant::now() < deadline,
                "missing terminal output {:?}",
                String::from_utf8_lossy(&view.snapshot())
            );
            thread::sleep(Duration::from_millis(30));
        }
        terminal.send(b"exit 7\r")?;
        loop {
            if let Some(code) = terminal.exit_code()? {
                assert_eq!(code, 7);
                break;
            }
            anyhow::ensure!(Instant::now() < deadline, "shell did not exit");
            thread::sleep(Duration::from_millis(30));
        }
        Ok(())
    }
}
