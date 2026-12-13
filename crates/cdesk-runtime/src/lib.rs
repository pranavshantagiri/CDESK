use portable_pty::{Child, CommandBuilder, MasterPty, PtySize, native_pty_system};
use std::{
    collections::VecDeque,
    io::{Read, Write},
    sync::{Arc, Mutex},
    thread,
};

const CAPACITY: usize = 64 * 1024;

#[derive(Default)]
struct History(VecDeque<u8>);

impl History {
    fn append(&mut self, bytes: &[u8]) {
        self.0.extend(bytes);
        self.0.drain(..self.0.len().saturating_sub(CAPACITY));
    }
}

/// A viewer can disconnect while the runtime continues draining terminal output.
#[derive(Clone)]
pub struct Viewer(Arc<Mutex<History>>);

impl Viewer {
    pub fn snapshot(&self) -> Vec<u8> {
        self.0.lock().unwrap().0.iter().copied().collect()
    }
}

pub struct Terminal {
    child: Box<dyn Child + Send + Sync>,
    input: Box<dyn Write + Send>,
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
        let mut output = pair.master.try_clone_reader()?;
        let input = pair.master.take_writer()?;
        let history = Viewer(Arc::default());
        let sink = history.clone();
        let (startup, ready) = std::sync::mpsc::channel();
        thread::Builder::new()
            .name("cdesk-output".into())
            .spawn(move || {
                let mut buf = [0; 4096];
                let mut initial = Vec::new();
                let mut probing = cfg!(windows);
                while let Ok(n) = output.read(&mut buf) {
                    if n == 0 {
                        break;
                    }
                    if probing {
                        initial.extend_from_slice(&buf[..n]);
                        let query = b"\x1b[6n";
                        if initial.len() < query.len() && query.starts_with(&initial) {
                            continue;
                        }
                        probing = false;
                        let needs_cursor = initial.starts_with(query);
                        let _ = startup.send(needs_cursor);
                        sink.0
                            .lock()
                            .unwrap()
                            .append(initial.strip_prefix(query).unwrap_or(&initial));
                    } else {
                        sink.0.lock().unwrap().append(&buf[..n]);
                    }
                }
            })?;
        let child = pair.slave.spawn_command(command)?;
        let mut terminal = Self {
            child,
            input,
            master: pair.master,
            history,
        };
        // ConPTY can request a cursor position before the first viewer exists.
        if cfg!(windows) && ready.recv_timeout(std::time::Duration::from_secs(2)) == Ok(true) {
            terminal.send(b"\x1b[1;1R")?;
        }
        Ok(terminal)
    }

    pub fn attach(&self) -> Viewer {
        self.history.clone()
    }

    pub fn send(&mut self, bytes: &[u8]) -> std::io::Result<()> {
        self.input.write_all(bytes)?;
        self.input.flush()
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
    fn bound_history_and_reject_invalid_dimensions() {
        let mut history = History::default();
        history.append(&vec![1; CAPACITY]);
        history.append(b"end");
        assert_eq!(history.0.len(), CAPACITY);
        assert!(history.0.make_contiguous().ends_with(b"end"));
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
