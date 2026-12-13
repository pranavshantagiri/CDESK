use std::{
    env, fs,
    path::{Path, PathBuf},
    process::ExitCode,
};

fn roots(source: &str, base: &Path) -> Result<Vec<PathBuf>, String> {
    let config = source.parse::<toml::Table>().map_err(|e| e.to_string())?;
    let entries = config
        .get("roots")
        .and_then(|v| v.as_array())
        .filter(|a| !a.is_empty())
        .ok_or("expected a nonempty roots array")?;
    entries
        .iter()
        .map(|v| {
            let name = v
                .as_str()
                .filter(|s| !s.trim().is_empty())
                .ok_or("each root must be a nonempty string")?;
            let path = base.join(name);
            let resolved = path
                .canonicalize()
                .map_err(|e| format!("{}: {e}", path.display()))?;
            if !resolved.is_dir() {
                return Err(format!("{} is not a directory", path.display()));
            }
            Ok(resolved)
        })
        .collect()
}

fn run() -> Result<(), String> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    const HELP: &str = "Usage: cdesk check <config.toml>";
    match args.as_slice() {
        [cmd, file] if cmd == "check" => {
            let path = Path::new(file);
            let source =
                fs::read_to_string(path).map_err(|e| format!("{}: {e}", path.display()))?;
            for root in roots(&source, path.parent().unwrap_or(Path::new(".")))? {
                println!("OK  {}", root.display());
            }
        }
        [flag] if flag == "--version" => println!("cdesk {}", env!("CARGO_PKG_VERSION")),
        [flag] if flag == "--help" => println!("{HELP}"),
        _ => return Err(HELP.into()),
    }
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("cdesk: {e}");
            ExitCode::FAILURE
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn resolves_relative_to_config() {
        let base = Path::new(env!("CARGO_MANIFEST_DIR"));
        assert_eq!(
            roots("roots=['src']", base).unwrap(),
            vec![base.join("src").canonicalize().unwrap()]
        );
    }
    #[test]
    fn rejects_bad_inputs() {
        for source in [
            "[",
            "roots=[]",
            "roots=[1]",
            "roots=[' ']",
            "roots=['Cargo.toml']",
            "roots=['missing-folder-abcdef']",
        ] {
            assert!(roots(source, Path::new(".")).is_err(), "{source}");
        }
    }
}
