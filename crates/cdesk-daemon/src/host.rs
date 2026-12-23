use crate::pipe;
use anyhow::{Context, Result, bail, ensure};
use cdesk_runtime::Terminal;
use portable_pty::CommandBuilder;
use std::{
    env,
    ffi::OsString,
    io::{self, Read, Write},
    os::windows::process::CommandExt,
    process::{Command, Stdio},
    thread::sleep,
    time::{Duration, Instant},
};
use windows_sys::Win32::System::Threading::CREATE_NO_WINDOW;

const VERSION: &[u8] = b"CDESK/1 ";
const HELP: &str = "cdeskd start PROGRAM [ARGS...]\ncdeskd list [--details]\ncdeskd attach ID (Ctrl+] to detach)\ncdeskd status ID\ncdeskd read ID [OFFSET]\ncdeskd input ID < BYTES\ncdeskd resize ID ROWS COLS\ncdeskd clear ID (finished only)\ncdeskd stop ID (terminates the session)";

fn exchange(id: u32, frame: &[u8]) -> Result<Vec<u8>> {
    ensure!(frame.len() <= VERSION.len() + 4096, "request too large");
    let pipe = pipe::connect(id).context("terminal connection failed before sending request")?;
    pipe::send(&pipe, frame).context("terminal request write failed")?;
    let reply =
        pipe::receive(&pipe, 96 * 1024).context("terminal reply missing after request write")?;
    ensure!(matches!(reply.first(), Some(0 | 1)), "invalid reply");
    Ok(reply)
}

pub fn request(id: u32, body: &[u8]) -> Result<Vec<u8>> {
    let reply = exchange(id, &[VERSION, body].concat())?;
    match reply.split_first() {
        Some((0, bytes)) => Ok(bytes.to_vec()),
        Some((1, error)) => bail!("{}", String::from_utf8_lossy(error)),
        _ => bail!("invalid reply"),
    }
}

// One child per visible pane. A closed input stream detaches the viewer.
fn bridge(id: u32) -> Result<()> {
    let mut input = io::stdin().lock();
    let mut output = io::stdout().lock();
    let mut header = [0; 4];
    let mut frame = [0u8; VERSION.len() + 4096];
    frame[..VERSION.len()].copy_from_slice(VERSION);
    while input.read(&mut header[..1])? != 0 {
        input.read_exact(&mut header[1..])?;
        let length = u32::from_le_bytes(header) as usize;
        ensure!(length <= 4096, "oversized viewer request");
        let body = &mut frame[VERSION.len()..VERSION.len() + length];
        input.read_exact(body)?;
        let response = if [b"input ".as_slice(), b"read ", b"resize "]
            .iter()
            .any(|prefix| body.starts_with(prefix))
        {
            exchange(id, &frame[..VERSION.len() + length])
        } else {
            Err(anyhow::anyhow!("unsupported viewer operation"))
        };
        // The host already returned the exact flag and payload expected by the viewer.
        let payload = response.unwrap_or_else(|error| format!("\x01{error}").into_bytes());
        output.write_all(&(payload.len() as u32).to_le_bytes())?;
        output.write_all(&payload)?;
        output.flush()?;
    }
    Ok(())
}

fn dispatch(term: &mut Terminal, body: &[u8], labels: &str) -> Result<Vec<u8>> {
    if let Some(bytes) = body.strip_prefix(b"input ") {
        ensure!(term.exit_code()?.is_none(), "terminal has exited");
        term.send(bytes)?;
        return Ok(Vec::new());
    }
    let status = match term.exit_code()? {
        Some(code) => format!("exit={code}"),
        None => "running".into(),
    };
    let fields = std::str::from_utf8(body)?.split(' ').collect::<Vec<_>>();
    match fields.as_slice() {
        ["status"] => Ok(format!("{status}\n").into_bytes()),
        ["details"] => Ok(format!("{status}\t{labels}\n").into_bytes()),
        ["resize", rows, cols] => {
            term.resize(rows.parse()?, cols.parse()?)?;
            Ok(Vec::new())
        }
        ["read", offset] => {
            let chunk = term.attach().read_since(offset.parse()?);
            let mut data = format!("{} {} {status}\n", chunk.start, chunk.next).into_bytes();
            data.extend(chunk.bytes);
            Ok(data)
        }
        _ => bail!("unknown request"),
    }
}

fn label(value: &std::ffi::OsStr) -> String {
    value
        .to_string_lossy()
        .chars()
        .filter(|c| !c.is_control())
        .take(240)
        .collect()
}

fn serve(args: &[OsString]) -> Result<()> {
    use std::path::Path;
    let cwd = env::current_dir()?;
    let program = Path::new(&args[0]).file_name().unwrap_or_default();
    let profile = env::var_os("CLAUDE_CONFIG_DIR").unwrap_or_else(|| "default".into());
    let labels = format!(
        "{}\t{}\t{}",
        label(program),
        label(Path::new(&profile).file_name().unwrap_or_default()),
        label(cwd.as_os_str())
    );
    let mut command = CommandBuilder::new(&args[0]);
    // On Windows portable-pty also imports registry values. Preserve the
    // caller's actual environment, including overrides and removed variables.
    command.env_clear();
    for (key, value) in env::vars_os() {
        command.env(key, value);
    }
    command.args(&args[1..]);
    command.cwd(cwd);
    let mut term = Terminal::spawn(command, 30, 100)?;
    let server = pipe::listen()?;
    loop {
        pipe::accept(&server)?;
        let mut stop = false;
        let response = pipe::receive(&server, 4096 + VERSION.len()).and_then(|msg| {
            let body = msg.strip_prefix(VERSION).context("unsupported protocol")?;
            if body == b"stop" || body == b"clear" {
                ensure!(
                    body == b"stop" || term.exit_code()?.is_some(),
                    "terminal is still running"
                );
                stop = true;
                Ok(Vec::new())
            } else {
                dispatch(&mut term, body, &labels)
            }
        });
        let (code, data) = match response {
            Ok(data) => (0, data),
            Err(error) => (1, error.to_string().into_bytes()),
        };
        let _ = pipe::send(&server, &[&[code][..], data.as_slice()].concat());
        pipe::disconnect(&server);
        if stop {
            return Ok(());
        }
    }
}

fn start(args: &[OsString]) -> Result<()> {
    use windows_sys::Win32::{
        Foundation::{HANDLE_FLAG_INHERIT, INVALID_HANDLE_VALUE, SetHandleInformation},
        System::Console::{GetStdHandle, STD_ERROR_HANDLE, STD_INPUT_HANDLE, STD_OUTPUT_HANDLE},
    };
    // This short-lived launcher must not pass its caller's capture pipes to the host.
    // Otherwise PowerShell waits for the entire session before returning its ID.
    for which in [STD_INPUT_HANDLE, STD_OUTPUT_HANDLE, STD_ERROR_HANDLE] {
        unsafe {
            let handle = GetStdHandle(which);
            if !handle.is_null() && handle != INVALID_HANDLE_VALUE {
                SetHandleInformation(handle, HANDLE_FLAG_INHERIT, 0);
            }
        }
    }
    let mut child = Command::new(env::current_exe()?)
        .arg("__serve")
        .args(args)
        .creation_flags(CREATE_NO_WINDOW)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()?;
    let deadline = Instant::now() + Duration::from_secs(15);
    loop {
        if let Some(status) = child.try_wait()? {
            bail!("terminal host failed to start ({status}). Check the program path.");
        }
        if request(child.id(), b"status").is_ok() {
            println!("{}", child.id());
            return Ok(());
        }
        if Instant::now() >= deadline {
            let _ = child.kill();
            let _ = child.wait();
            bail!("terminal host startup timed out");
        }
        sleep(Duration::from_millis(40));
    }
}

pub fn run() -> Result<()> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    if args.len() > 1 {
        if args[0] == "__serve" {
            return serve(&args[1..]);
        }
        if args[0] == "start" {
            return start(&args[1..]);
        }
    }
    let words = args
        .iter()
        .map(|s| s.to_str().context("invalid argument"))
        .collect::<Result<Vec<_>>>()?;
    let bytes = match words.as_slice() {
        [] | ["--help"] => {
            println!("{HELP}");
            return Ok(());
        }
        ["attach", id] => return crate::attach::attach(id.parse()?),
        ["bridge", id] => return bridge(id.parse()?),
        ["list"] | ["list", "--details"] => {
            let operation: &[u8] = if words.len() == 2 {
                b"details"
            } else {
                b"status"
            };
            for entry in std::fs::read_dir(r"\\.\pipe\")?.flatten() {
                let name = entry.file_name();
                if let Some(id) = name
                    .to_string_lossy()
                    .strip_prefix("cdesk-v1-")
                    .and_then(|s| s.parse().ok())
                    && let Ok(data) = request(id, operation)
                {
                    print!("{id} {}", String::from_utf8_lossy(&data));
                }
            }
            return Ok(());
        }
        [op @ ("status" | "stop" | "clear"), id] => request(id.parse()?, op.as_bytes())?,
        ["read", id] => request(id.parse()?, b"read 0")?,
        ["read", id, offset] => request(id.parse()?, format!("read {offset}").as_bytes())?,
        ["resize", id, rows, cols] => {
            request(id.parse()?, format!("resize {rows} {cols}").as_bytes())?
        }
        ["input", id] => {
            let mut data = b"input ".to_vec();
            io::stdin().take(4091).read_to_end(&mut data)?;
            request(id.parse()?, &data)?
        }
        _ => bail!("{HELP}"),
    };
    io::stdout().write_all(&bytes)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn absent_host_fails_before_sending_stop() {
        let error = request(0, b"stop").unwrap_err();
        assert!(error.to_string().contains("before sending"));
    }

    #[test]
    fn oversized_frames_fail_before_connecting() {
        let frame = vec![0; VERSION.len() + 4097];
        assert_eq!(
            exchange(0, &frame).unwrap_err().to_string(),
            "request too large"
        );
    }
}
