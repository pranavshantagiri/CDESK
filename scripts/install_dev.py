"""Stage a local Windows client for installation with uv, without editing sources."""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def install():
    root = Path(__file__).resolve().parents[1]
    daemon = root / "target/release/cdeskd.exe"
    if not daemon.is_file():
        sys.exit("Run cargo build --release --locked -p cdesk-daemon first")
    with TemporaryDirectory(prefix="cdesk tool ") as folder:
        stage = Path(folder)
        source = root / "clients/textual"
        shutil.copy2(source / "pyproject.toml", stage)
        shutil.copytree(source / "cdesk", stage / "cdesk", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy2(daemon, stage / "cdesk")
        subprocess.run(["uv", "tool", "install", "--native-tls", "--reinstall", "--python", sys.executable, str(stage)],
                       check=True)


if __name__ == "__main__":
    install()
