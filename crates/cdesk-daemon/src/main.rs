#[cfg(windows)]
mod attach;
#[cfg(windows)]
mod host;
#[cfg(windows)]
mod pipe;
#[cfg(windows)]
use host::request;

#[cfg(windows)]
fn main() -> anyhow::Result<()> {
    host::run()
}

#[cfg(not(windows))]
fn main() {
    eprintln!("cdeskd currently requires Windows and ConPTY");
    std::process::exit(1);
}
