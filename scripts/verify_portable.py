from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
from zipfile import ZipFile

with TemporaryDirectory(prefix="CDESK test ") as tmp:
    home = Path(tmp)
    with ZipFile("target/CDESK-Early-Alpha-windows-x64.zip") as archive:
        assert archive.testzip() is None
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
