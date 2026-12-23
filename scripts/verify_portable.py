from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
from time import monotonic, sleep
from zipfile import ZipFile


def cleanup_extraction(cleanup):
    # Windows can briefly retain locks on either the UI or daemon after exit.
    deadline = monotonic() + 15
    while True:
        try:
            cleanup()
            return
        except PermissionError:
            if monotonic() >= deadline:
                raise
            sleep(0.05)


def check_shell(run, exe, host):
    failure = None
    try:
        if run(exe, "status", host) != b"running":
            raise RuntimeError("Portable host did not report running")
        run(exe, "resize", host, "25", "80")
        run(exe, "read", host)
    except Exception as error:
        failure = error
        raise
    finally:
        try:
            run(exe, "stop", host)
        except Exception as stop_error:
            if failure is None:
                raise
            failure.add_note(f"Shutdown also failed: {stop_error}")


if __name__ == "__main__":
    extraction = TemporaryDirectory(prefix="CDESK test ")
    try:
        tmp = extraction.name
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
            return subprocess.check_output([app / exe, *args], cwd=home, env=env, timeout=90).strip()
        print(run("cdesk-ui.exe", "--smoke-test"))
        exe = "cdeskd.exe"
        host = str(int(run(exe, "start", env["COMSPEC"], "/d", "/q")))
        check_shell(run, exe, host)
        print("Portable shell, reconnect and shutdown passed")
    finally:
        cleanup_extraction(extraction.cleanup)
