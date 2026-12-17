from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
from zipfile import ZipFile

with TemporaryDirectory(prefix="CDESK test ") as tmp:
    home = Path(tmp)
    zip_path = Path("target/CDESK-Early-Alpha-windows-x64.zip")
    expected, name = zip_path.with_name("SHA256SUMS.txt").read_text(encoding="ascii").split()
    with zip_path.open("rb") as stream:
        if zip_path.name != name or file_digest(stream, "sha256").hexdigest() != expected:
            raise RuntimeError("Portable archive SHA-256 mismatch")
    with ZipFile(zip_path) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("Corrupt archive")
        archive.extractall(home)
    app = home / "cdesk-ui"
    env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT")}
    env.update(PATH=str(Path(env["SYSTEMROOT"]) / "System32"), USERPROFILE=tmp, TEMP=tmp, TMP=tmp,
               APPDATA=tmp, LOCALAPPDATA=tmp)
    def run(exe, *args):
        return subprocess.check_output([app / exe, *args], cwd=home, env=env, timeout=30).strip()
    print(run("cdesk-ui.exe", "--smoke-test"))
    exe = "cdeskd.exe"
    host = str(int(run(exe, "start", env["COMSPEC"], "/d", "/q")))
    try:
        assert run(exe, "status", host)==b"running"
        run(exe, "resize", host, "25", "80")
        run(exe, "read", host)
        print("Portable shell and reconnect passed")
    finally:
        run(exe, "stop", host)
