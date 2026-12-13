#![cfg(windows)]

use std::{
    io::{Read, Write},
    process::{Command, Output, Stdio},
    thread,
    time::{Duration, Instant},
};

fn client() -> Command {
    Command::new(env!("CARGO_BIN_EXE_cdeskd"))
}

#[test]
fn viewer_can_exchange_frames_but_cannot_shutdown_host() {
    let host = Host::start("fixture-bridge");
    let mut bridge = client()
        .args(["bridge", &host.0])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    let mut input = bridge.stdin.take().unwrap();
    let mut output = bridge.stdout.take().unwrap();
    for (body, code) in [
        ("resize 24 80", 0),
        ("stop", 1),
        ("input echo bridge-%CLAUDE_CONFIG_DIR%\r", 0),
        ("read 0", 0),
    ] {
        input.write_all(&(body.len() as u32).to_le_bytes()).unwrap();
        input.write_all(body.as_bytes()).unwrap();
        let mut header = [0; 4];
        output.read_exact(&mut header).unwrap();
        let mut bytes = vec![0; u32::from_le_bytes(header) as usize];
        output.read_exact(&mut bytes).unwrap();
        assert_eq!(bytes[0], code);
    }
    drop(input);
    assert!(bridge.wait().unwrap().success());
    assert_eq!(host.status(), "running");
    host.read_until(0, "bridge-fixture-bridge");
}

fn success(output: Output) -> Vec<u8> {
    assert!(
        output.status.success(),
        "client failed: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    output.stdout
}

// Each operation spawns a new client. No client is alive between calls.
struct Host(String);

impl Host {
    fn start(profile: &str) -> Self {
        let mut path = std::env::var_os("PATH").unwrap();
        path.push(";C:\\cdesk-path-fixture");
        let response = client()
            .args(["start", "cmd.exe", "/d", "/q"])
            .env("CLAUDE_CONFIG_DIR", profile)
            .env("PATH", path)
            .output()
            .unwrap();
        let id = String::from_utf8(success(response)).unwrap();
        Self(id.trim().parse::<u32>().unwrap().to_string())
    }

    fn input(&self, bytes: &[u8]) {
        let mut child = client()
            .args(["input", &self.0])
            .stdin(Stdio::piped())
            .stderr(Stdio::piped())
            .spawn()
            .unwrap();
        child.stdin.take().unwrap().write_all(bytes).unwrap();
        success(child.wait_with_output().unwrap());
    }

    fn status(&self) -> String {
        let response = client().args(["status", &self.0]).output().unwrap();
        String::from_utf8(success(response))
            .unwrap()
            .trim()
            .to_owned()
    }

    fn read_until(&self, offset: u64, expected: &str) -> (u64, String) {
        let deadline = Instant::now() + Duration::from_secs(10);
        loop {
            let response = client()
                .args(["read", &self.0, &offset.to_string()])
                .output()
                .unwrap();
            let frame = success(response);
            let mut parts = frame.splitn(2, |&b| b == b'\n');
            let header = std::str::from_utf8(parts.next().unwrap()).unwrap();
            let body = parts.next().unwrap();
            let mut fields = header.split_whitespace();
            let start = fields.next().unwrap().parse::<u64>().unwrap();
            let next = fields.next().unwrap().parse::<u64>().unwrap();
            assert_eq!(fields.next(), Some("running"));
            assert_eq!(start, offset);
            assert_eq!(next - start, body.len() as u64);
            let text = String::from_utf8_lossy(body);
            if text.contains(expected) {
                return (next, text.into_owned());
            }
            assert!(Instant::now() < deadline, "terminal never produced marker");
            thread::sleep(Duration::from_millis(40));
        }
    }
}

impl Drop for Host {
    fn drop(&mut self) {
        let stopped = client()
            .args(["stop", &self.0])
            .output()
            .is_ok_and(|result| result.status.success());
        if !stopped && !thread::panicking() {
            panic!("could not stop test host {}", self.0);
        }
    }
}

#[test]
fn independent_clients_resume_two_isolated_terminals() {
    let first = Host::start("fixture-alpha");
    let second = Host::start("fixture-beta");
    assert_ne!(first.0, second.0);
    let listing = String::from_utf8(success(client().arg("list").output().unwrap())).unwrap();
    let details = String::from_utf8(success(
        client().args(["list", "--details"]).output().unwrap(),
    ))
    .unwrap();
    assert!(details.contains(&format!("{} running\tcmd.exe\tfixture-alpha\t", first.0)));
    assert!(details.contains(&format!("{} running\tcmd.exe\tfixture-beta\t", second.0)));
    assert!(
        !client()
            .args(["clear", &first.0])
            .output()
            .unwrap()
            .status
            .success()
    );
    for host in [&first, &second] {
        assert!(
            listing
                .lines()
                .any(|line| line == format!("{} running", host.0))
        );
        assert_eq!(host.status(), "running");
        success(
            client()
                .args(["resize", &host.0, "32", "100"])
                .output()
                .unwrap(),
        );
        host.input(b"echo initial-%CLAUDE_CONFIG_DIR%\r");
    }
    let (_, alpha) = first.read_until(0, "initial-fixture-alpha");
    let (cursor, beta) = second.read_until(0, "initial-fixture-beta");
    assert!(!alpha.contains("fixture-beta"));
    assert!(!beta.contains("fixture-alpha"));
    second.input(b"echo %PATH:~-18%\r");
    second.read_until(cursor, "cdesk-path-fixture");

    // Stop the first host with a running shell. The second must remain intact.
    drop(first);
    second.input(b"echo resumed-%CLAUDE_CONFIG_DIR%\r");
    let (_, delta) = second.read_until(cursor, "resumed-fixture-beta");
    assert!(!delta.contains("initial-fixture-beta"));
    second.input(b"exit 7\r");
    let deadline = Instant::now() + Duration::from_secs(10);
    while second.status() != "exit=7" {
        assert!(Instant::now() < deadline, "shell exit status was lost");
        thread::sleep(Duration::from_millis(40));
    }
}

#[test]
fn unsupported_frames_do_not_stop_the_host() {
    use std::{fs::OpenOptions, io::Read};
    let host = Host::start("fixture-protocol");
    for request in [
        b"CDESK/2 stop".as_slice(),
        b"CDESK/1 resize 0 80",
        b"CDESK/1 bogus",
    ] {
        let deadline = Instant::now() + Duration::from_secs(5);
        let path = format!(r"\\.\pipe\cdesk-v1-{}", host.0);
        let mut pipe = loop {
            match OpenOptions::new().read(true).write(true).open(&path) {
                Ok(file) => break file,
                Err(_) if Instant::now() < deadline => thread::sleep(Duration::from_millis(10)),
                Err(error) => panic!("opening test pipe failed: {error}"),
            }
        };
        pipe.write_all(&(request.len() as u32).to_le_bytes())
            .unwrap();
        pipe.write_all(request).unwrap();
        let mut response = [0u8; 5];
        pipe.read_exact(&mut response).unwrap();
        assert_eq!(response[4], 1);
        drop(pipe);
        assert_eq!(host.status(), "running");
    }
}
