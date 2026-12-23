use anyhow::{Result, bail, ensure};
use std::{
    fs::{File, OpenOptions},
    io::{self, Read, Write},
    os::windows::{
        fs::OpenOptionsExt,
        io::{AsRawHandle, FromRawHandle},
    },
    ptr::null_mut,
    thread::sleep,
    time::{Duration, Instant},
};
use windows_sys::Win32::{
    Foundation::{
        ERROR_NO_DATA, ERROR_PIPE_BUSY, ERROR_PIPE_CONNECTED, INVALID_HANDLE_VALUE, LocalFree,
    },
    Security::{
        Authorization::{ConvertStringSecurityDescriptorToSecurityDescriptorW, SDDL_REVISION_1},
        SECURITY_ATTRIBUTES,
    },
    Storage::FileSystem::{
        FILE_FLAG_FIRST_PIPE_INSTANCE, PIPE_ACCESS_DUPLEX, SECURITY_IDENTIFICATION,
        SECURITY_SQOS_PRESENT,
    },
    System::{
        Pipes::*,
        Threading::{OpenProcess, PROCESS_QUERY_LIMITED_INFORMATION, QueryFullProcessImageNameW},
    },
};

const LIMIT: usize = 96 * 1024;
const WAIT: Duration = Duration::from_secs(3);

fn name(id: u32) -> String {
    format!(r"\\.\pipe\cdesk-v1-{id}")
}

pub fn listen() -> Result<File> {
    let path: Vec<_> = name(std::process::id()).encode_utf16().chain([0]).collect();
    let mut descriptor = null_mut();
    // Only the object's owner may open the pipe. Reject remote and duplicate servers.
    // SAFETY: Both strings are NUL terminated and the descriptor lives through creation.
    unsafe {
        if ConvertStringSecurityDescriptorToSecurityDescriptorW(
            windows_sys::w!("D:P(A;;GA;;;OW)"),
            SDDL_REVISION_1,
            &mut descriptor,
            null_mut(),
        ) == 0
        {
            return Err(io::Error::last_os_error().into());
        }
        let sa = SECURITY_ATTRIBUTES {
            nLength: size_of::<SECURITY_ATTRIBUTES>() as u32,
            lpSecurityDescriptor: descriptor,
            bInheritHandle: 0,
        };
        let handle = CreateNamedPipeW(
            path.as_ptr(),
            PIPE_ACCESS_DUPLEX | FILE_FLAG_FIRST_PIPE_INSTANCE,
            PIPE_REJECT_REMOTE_CLIENTS,
            1,
            (LIMIT + 4) as u32,
            8192,
            0,
            &sa,
        );
        let error = io::Error::last_os_error();
        LocalFree(descriptor);
        if handle == INVALID_HANDLE_VALUE {
            return Err(error.into());
        }
        Ok(File::from_raw_handle(handle))
    }
}

fn image_path(handle: windows_sys::Win32::Foundation::HANDLE) -> io::Result<Vec<u16>> {
    use windows_sys::Win32::Foundation::ERROR_INSUFFICIENT_BUFFER;
    let mut path = vec![0u16; 512];
    loop {
        let mut len = path.len() as u32;
        // SAFETY: the caller keeps the process handle valid and the buffer has len UTF-16 units.
        if unsafe { QueryFullProcessImageNameW(handle, 0, path.as_mut_ptr(), &mut len) } != 0 {
            path.truncate(len as usize);
            return Ok(path);
        }
        let error = io::Error::last_os_error();
        if error.raw_os_error() != Some(ERROR_INSUFFICIENT_BUFFER as i32) || path.len() >= 32768 {
            return Err(error);
        }
        path.resize(32768, 0);
    }
}

#[test]
fn running_image_matches_itself() {
    verify_host(std::process::id()).unwrap();
}

fn verify_host(pid: u32) -> Result<()> {
    use std::os::windows::io::OwnedHandle;
    use std::sync::OnceLock;
    use windows_sys::Win32::System::Threading::GetCurrentProcess;

    // A loader path can contain a junction such as Scoop's "current". Compare
    // both running images using the same API, without following a mutable link.
    static OWN_IMAGE: OnceLock<Vec<u16>> = OnceLock::new();
    if OWN_IMAGE.get().is_none() {
        // SAFETY: this pseudo-handle is always valid in the calling process.
        let _ = OWN_IMAGE.set(image_path(unsafe { GetCurrentProcess() })?);
    }
    // SAFETY: own the process handle until the path query completes. The Win32
    // length is in UTF-16 code units, excluding the terminating NUL on return.
    let process = unsafe {
        let handle = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid);
        if handle.is_null() {
            return Err(io::Error::last_os_error().into());
        }
        OwnedHandle::from_raw_handle(handle)
    };
    let candidate = image_path(process.as_raw_handle())?;
    let matches = OWN_IMAGE.get() == Some(&candidate);
    ensure!(matches, "unexpected terminal host executable");
    Ok(())
}

pub fn connect(id: u32) -> Result<File> {
    let deadline = Instant::now() + WAIT;
    let path = name(id);
    loop {
        match OpenOptions::new()
            .read(true)
            .write(true)
            .security_qos_flags(SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION)
            .open(&path)
        {
            Ok(file) => {
                let mut pid = 0;
                // SAFETY: file owns the handle for the duration of the query.
                ensure!(
                    unsafe { GetNamedPipeServerProcessId(file.as_raw_handle(), &mut pid) } != 0
                        && pid == id,
                    "wrong pipe server"
                );
                verify_host(pid).map_err(|error| error.context("terminal image check failed"))?;
                return Ok(file);
            }
            Err(e)
                if e.raw_os_error() == Some(ERROR_PIPE_BUSY as i32)
                    && Instant::now() < deadline =>
            {
                sleep(Duration::from_millis(5))
            }
            Err(e) => return Err(e.into()),
        }
    }
}

pub fn accept(file: &File) -> Result<()> {
    // SAFETY: synchronous pipe, no OVERLAPPED storage required.
    if unsafe { ConnectNamedPipe(file.as_raw_handle(), null_mut()) } == 0 {
        let error = io::Error::last_os_error();
        if error.raw_os_error() == Some(ERROR_NO_DATA as i32) {
            // The client disconnected between opening the pipe and accept.
            // The receive loop will fail and reset this instance.
            return Ok(());
        }
        if error.raw_os_error() != Some(ERROR_PIPE_CONNECTED as i32) {
            return Err(error.into());
        }
    }
    Ok(())
}

fn available(file: &File) -> io::Result<usize> {
    let mut size = 0;
    // SAFETY: only query the byte count, with no destination buffer.
    if unsafe {
        PeekNamedPipe(
            file.as_raw_handle(),
            null_mut(),
            0,
            null_mut(),
            &mut size,
            null_mut(),
        )
    } == 0
    {
        return Err(io::Error::last_os_error());
    }
    Ok(size as usize)
}

pub fn disconnect(file: &File) {
    // Give the client time to consume its response without waiting indefinitely on flush.
    let deadline = Instant::now() + WAIT;
    while available(file).is_ok() && Instant::now() < deadline {
        sleep(Duration::from_millis(3));
    }
    // SAFETY: the server owns this pipe and processes one connection at a time.
    unsafe {
        DisconnectNamedPipe(file.as_raw_handle());
    }
}

pub fn send(mut file: &File, data: &[u8]) -> Result<()> {
    ensure!(data.len() <= LIMIT, "frame too large");
    file.write_all(&(data.len() as u32).to_le_bytes())?;
    file.write_all(data)?;
    Ok(())
}

pub fn receive(mut file: &File, limit: usize) -> Result<Vec<u8>> {
    let deadline = Instant::now() + WAIT;
    let wait = |n| -> Result<()> {
        while available(file)? < n {
            if Instant::now() >= deadline {
                bail!("pipe timed out");
            }
            sleep(Duration::from_millis(3));
        }
        Ok(())
    };
    wait(4)?;
    let mut header = [0; 4];
    file.read_exact(&mut header)?;
    let count = u32::from_le_bytes(header) as usize;
    ensure!(count <= limit.min(LIMIT), "frame too large");
    wait(count)?;
    let mut data = vec![0; count];
    file.read_exact(&mut data)?;
    Ok(data)
}
