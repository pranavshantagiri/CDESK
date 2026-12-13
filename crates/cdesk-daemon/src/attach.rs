//! Interactive Windows viewer. Dropping the viewer never terminates the PTY.
use anyhow::{Context, Result, ensure};
use std::io::{self, Write};
use std::time::{Duration, Instant};
use windows_sys::Win32::{Foundation::HANDLE, System::Console::*};

struct Mode {
    handle: HANDLE,
    original: u32,
}

fn check(success: i32) -> io::Result<()> {
    if success == 0 {
        Err(io::Error::last_os_error())
    } else {
        Ok(())
    }
}

impl Mode {
    fn set(which: STD_HANDLE, enable: u32, disable: u32) -> Result<Self> {
        // These handles belong to the console. Do not close them.
        let handle = unsafe { GetStdHandle(which) };
        let mut original = 0;
        check(unsafe { GetConsoleMode(handle, &mut original) })
            .context("attach needs an interactive Windows console")?;
        check(unsafe { SetConsoleMode(handle, (original & !disable) | enable) })?;
        Ok(Self { handle, original })
    }

    fn dimensions(&self) -> Result<(i32, i32)> {
        let mut info = CONSOLE_SCREEN_BUFFER_INFO::default();
        check(unsafe { GetConsoleScreenBufferInfo(self.handle, &mut info) })?;
        let rect = info.srWindow;
        let rows = i32::from(rect.Bottom) - i32::from(rect.Top) + 1;
        let cols = i32::from(rect.Right) - i32::from(rect.Left) + 1;
        Ok((rows.clamp(1, 32767), cols.clamp(1, 32767)))
    }
}

impl Drop for Mode {
    fn drop(&mut self) {
        unsafe { SetConsoleMode(self.handle, self.original) };
    }
}

#[derive(Default)]
struct Keyboard {
    high: Option<u16>,
}

impl Keyboard {
    fn poll(&mut self, handle: HANDLE) -> Result<(Vec<u8>, bool)> {
        let mut count = 0;
        check(unsafe { GetNumberOfConsoleInputEvents(handle, &mut count) })?;
        let mut bytes = Vec::new();
        if count != 0 {
            let mut records = [INPUT_RECORD::default(); 128];
            let limit = count.min(records.len() as u32);
            check(unsafe { ReadConsoleInputW(handle, records.as_mut_ptr(), limit, &mut count) })?;
            for event in &records[..count as usize] {
                if u32::from(event.EventType) == KEY_EVENT {
                    // The event tag selects the key member of the Win32 union.
                    let key = unsafe { event.Event.KeyEvent };
                    if key.bKeyDown != 0 && self.key(key, &mut bytes) {
                        return Ok((bytes, true));
                    }
                }
            }
        }
        Ok((bytes, false))
    }

    fn key(&mut self, key: KEY_EVENT_RECORD, out: &mut Vec<u8>) -> bool {
        let unit = unsafe { key.uChar.UnicodeChar };
        let ctrl = key.dwControlKeyState & (LEFT_CTRL_PRESSED | RIGHT_CTRL_PRESSED) != 0;
        if unit == 0x1d || (key.wVirtualKeyCode == 0xdd && ctrl) {
            return true;
        }
        // Some console hosts expose navigation keys as untranslated records.
        let fallback = match key.wVirtualKeyCode {
            0x21 => b"\x1b[5~".as_slice(),
            0x22 => b"\x1b[6~",
            0x23 => b"\x1b[F",
            0x24 => b"\x1b[H",
            0x25 => b"\x1b[D",
            0x26 => b"\x1b[A",
            0x27 => b"\x1b[C",
            0x28 => b"\x1b[B",
            0x2d => b"\x1b[2~",
            0x2e => b"\x1b[3~",
            _ => b"",
        };
        for _ in 0..key.wRepeatCount.clamp(1, 64) {
            if unit == 0 {
                out.extend_from_slice(fallback);
                continue;
            }
            if let Some(high) = self.high.take() {
                if let Some(Ok(ch)) = char::decode_utf16([high, unit]).next() {
                    out.extend_from_slice(ch.encode_utf8(&mut [0; 4]).as_bytes());
                    continue;
                }
                out.extend_from_slice("�".as_bytes());
            }
            if (0xd800..=0xdbff).contains(&unit) {
                self.high = Some(unit);
            } else {
                let ch = char::from_u32(u32::from(unit)).unwrap_or(char::REPLACEMENT_CHARACTER);
                out.extend_from_slice(ch.encode_utf8(&mut [0; 4]).as_bytes());
            }
        }
        false
    }
}

fn frame(data: &[u8]) -> Result<(u64, u64, bool, &[u8])> {
    let end = data
        .iter()
        .position(|b| *b == b'\n')
        .context("missing read header")?;
    let mut parts = std::str::from_utf8(&data[..end])?.split_whitespace();
    let start: u64 = parts.next().context("missing start")?.parse()?;
    let next: u64 = parts.next().context("missing next")?.parse()?;
    let status = parts.next().context("missing child status")?;
    if status != "running" {
        status
            .strip_prefix("exit=")
            .context("unknown child status")?
            .parse::<u32>()?;
    }
    let bytes = &data[end + 1..];
    ensure!(
        parts.next().is_none() && next.checked_sub(start) == Some(bytes.len() as u64),
        "invalid read offsets"
    );
    Ok((start, next, status != "running", bytes))
}

// A UTF-8 character may straddle two replies. Windows stdout requires UTF-8.
fn render(pending: &mut Vec<u8>, done: bool, out: &mut impl Write) -> io::Result<()> {
    // Nested ConPTY requests Win32 input mode. Forwarding it would encode
    // Ctrl+] as a CSI record before the local detach handler can see it.
    const WIN32_INPUT: &str = "\x1b[?9001h";
    let mut offset = 0;
    while let Err(err) = std::str::from_utf8(&pending[offset..]) {
        offset += err.valid_up_to();
        if let Some(len) = err.error_len() {
            offset += len;
        } else {
            break;
        }
    }
    let mut len = if done || std::str::from_utf8(&pending[offset..]).is_ok() {
        pending.len()
    } else {
        offset
    };
    if !done {
        for n in 1..WIN32_INPUT.len() {
            if pending[..len].ends_with(&WIN32_INPUT.as_bytes()[..n]) {
                len -= n;
                break;
            }
        }
    }
    if len > 0 {
        let text = String::from_utf8_lossy(&pending[..len]);
        for part in text.split(WIN32_INPUT) {
            out.write_all(part.as_bytes())?;
        }
        out.flush()?;
        pending.drain(..len);
    }
    Ok(())
}

pub fn attach(id: u32) -> Result<()> {
    let output = Mode::set(
        STD_OUTPUT_HANDLE,
        ENABLE_PROCESSED_OUTPUT | ENABLE_VIRTUAL_TERMINAL_PROCESSING,
        0,
    )?;
    let input = Mode::set(
        STD_INPUT_HANDLE,
        ENABLE_EXTENDED_FLAGS | ENABLE_VIRTUAL_TERMINAL_INPUT,
        ENABLE_PROCESSED_INPUT
            | ENABLE_ECHO_INPUT
            | ENABLE_LINE_INPUT
            | ENABLE_QUICK_EDIT_MODE
            | ENABLE_MOUSE_INPUT,
    )?;
    let mut keyboard = Keyboard::default();
    let mut size = None;
    let mut cursor = 0;
    let mut pending = Vec::new();
    let mut idle_after_exit = None;
    let mut out = io::stdout().lock();
    loop {
        let data = crate::request(id, format!("read {cursor}").as_bytes())?;
        let (start, next, done, bytes) = frame(&data)?;
        if start != cursor {
            pending.clear();
            out.write_all(b"\r\n[earlier output no longer buffered]\r\n")?;
        }
        pending.extend_from_slice(bytes);
        if !bytes.is_empty() {
            idle_after_exit = None;
        }
        let drained = done
            && idle_after_exit.get_or_insert_with(Instant::now).elapsed()
                >= Duration::from_millis(200);
        render(&mut pending, drained, &mut out)?;
        cursor = next;
        if drained {
            return Ok(());
        }
        if done {
            std::thread::sleep(Duration::from_millis(25));
            continue;
        }
        let (typed, detach) = keyboard.poll(input.handle)?;
        if detach {
            return Ok(());
        }
        let dims = output.dimensions()?;
        if size != Some(dims) {
            crate::request(id, format!("resize {} {}", dims.0, dims.1).as_bytes())?;
            size = Some(dims);
        }
        for chunk in typed.chunks(4000) {
            crate::request(id, &[b"input ".as_slice(), chunk].concat())?;
        }
        std::thread::sleep(Duration::from_millis(
            if typed.is_empty() && bytes.is_empty() {
                40
            } else {
                12
            },
        ));
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn read_header_is_separate_from_untrusted_bytes() {
        assert_eq!(
            frame(b"100 102 running\n\n\xff").unwrap(),
            (100, 102, false, b"\n\xff".as_slice())
        );
        assert!(frame(b"0 0 exit=7\n").unwrap().2);
        assert!(frame(b"5 4 running\n").is_err());
        assert!(frame(b"0 1 running\n").is_err());
    }

    #[test]
    fn nested_win32_input_mode_is_not_forwarded_across_any_split() {
        let stream = b"ok\x1b[?9001h\x1b[1mhi\x1b[?9001h";
        for i in 0..=stream.len() {
            let mut out = Vec::new();
            let mut pending = stream[..i].to_vec();
            render(&mut pending, false, &mut out).unwrap();
            pending.extend_from_slice(&stream[i..]);
            render(&mut pending, true, &mut out).unwrap();
            assert_eq!(out, b"ok\x1b[1mhi");
        }
    }

    #[test]
    fn incomplete_utf8_waits_for_next_reply() {
        let mut out = Vec::new();
        let mut pending = b"ok\xff\xe2".to_vec();
        render(&mut pending, false, &mut out).unwrap();
        assert_eq!(pending, [0xe2]);
        pending.extend_from_slice(b"\x82\xac");
        render(&mut pending, true, &mut out).unwrap();
        assert_eq!(out, "ok�€".as_bytes());
    }

    #[test]
    fn key_events_detach_locally_and_join_surrogates() {
        let mut keys = Keyboard::default();
        let mut bytes = Vec::new();
        let key = |unit| KEY_EVENT_RECORD {
            uChar: KEY_EVENT_RECORD_0 { UnicodeChar: unit },
            ..Default::default()
        };
        assert!(!keys.key(key(0xd83d), &mut bytes));
        assert!(!keys.key(key(0xde00), &mut bytes));
        assert!(keys.key(key(0x1d), &mut bytes));
        assert_eq!(bytes, "😀".as_bytes());
    }
}
