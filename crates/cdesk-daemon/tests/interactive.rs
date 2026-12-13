#![cfg(windows)]

use anyhow::{Result, ensure};
use cdesk_runtime::Terminal;
use portable_pty::CommandBuilder;
use std::process::Command;
use std::thread::sleep;
use std::time::{Duration, Instant};

const DAEMON: &str = env!("CARGO_BIN_EXE_cdeskd");

struct Session(String);

impl Drop for Session {
    fn drop(&mut self) {
        let _ = Command::new(DAEMON).args(["stop", &self.0]).output();
    }
}

impl Session {
    fn start() -> Result<Self> {
        let output = Command::new(DAEMON)
            .args(["start", "cmd.exe", "/d", "/q", "/k", "echo CDESK_READY"])
            .output()?;
        ensure!(output.status.success(), "start failed: {output:?}");
        let id: u32 = std::str::from_utf8(&output.stdout)?.trim().parse()?;
        Ok(Self(id.to_string()))
    }

    fn attach(&self) -> Result<Terminal> {
        let mut command = CommandBuilder::new(DAEMON);
        command.args(["attach", &self.0]);
        Terminal::spawn(command, 24, 80)
    }

    fn status(&self) -> Result<String> {
        let output = Command::new(DAEMON).args(["status", &self.0]).output()?;
        ensure!(output.status.success(), "status failed: {output:?}");
        Ok(String::from_utf8(output.stdout)?.trim().to_owned())
    }
}

fn wait_output(client: &Terminal, expected: &str) -> Result<()> {
    let deadline = Instant::now() + Duration::from_secs(10);
    let view = client.attach();
    loop {
        let bytes = view.snapshot();
        let text = String::from_utf8_lossy(&bytes);
        if text.contains(expected) {
            return Ok(());
        }
        ensure!(Instant::now() < deadline, "missing {expected:?}: {text:?}");
        sleep(Duration::from_millis(30));
    }
}

fn wait_exit(client: &mut Terminal) -> Result<()> {
    let deadline = Instant::now() + Duration::from_secs(10);
    loop {
        if let Some(code) = client.exit_code()? {
            ensure!(code == 0, "attach failed with {code}");
            return Ok(());
        }
        ensure!(
            Instant::now() < deadline,
            "attach did not exit: {:?}",
            String::from_utf8_lossy(&client.attach().snapshot())
        );
        sleep(Duration::from_millis(30));
    }
}

#[test]
fn ctrl_bracket_detaches_and_reconnecting_preserves_shell_state() -> Result<()> {
    let session = Session::start()?;
    let mut first = session.attach()?;
    wait_output(&first, "CDESK_READY")?;
    first.resize(30, 96)?;
    first.send(b"set CDESK_VALUE=preserved\recho before-%CDESK_VALUE%\r")?;
    wait_output(&first, "before-preserved")?;
    first.send(b"\x1d")?;
    wait_exit(&mut first)?;
    drop(first);
    assert_eq!(session.status()?, "running");

    let mut second = session.attach()?;
    wait_output(&second, "before-preserved")?;
    second.send(b"echo after-%CDESK_VALUE%\rexit 7\r")?;
    wait_output(&second, "after-preserved")?;
    wait_exit(&mut second)?;
    assert_eq!(session.status()?, "exit=7");
    Ok(())
}
