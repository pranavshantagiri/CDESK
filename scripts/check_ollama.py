"""Run from the project root with PYTHONPATH=clients/textual. Never install models."""
import argparse
import os
from pathlib import Path
import shutil
import socket
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from unittest.mock import patch

from cdesk import models


TAGS = ("qwen2.5-coder:0.5b", "qwen3:0.6b")


def verify(exe, home, port, discovery_only):
    # Only use the existing model store. Disable startup pruning, cloud features,
    # history and external HTTP access through a deliberately unavailable proxy.
    store = Path(os.environ.get("OLLAMA_MODELS", Path.home() / ".ollama/models")).resolve(strict=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("OLLAMA_")}
    env.update(OLLAMA_MODELS=str(store), OLLAMA_HOST=f"http://127.0.0.1:{port}",
               OLLAMA_NO_CLOUD="1", OLLAMA_NOPRUNE="1", OLLAMA_NOHISTORY="1",
               OLLAMA_MAX_LOADED_MODELS="1", OLLAMA_CONTEXT_LENGTH="1024",
               USERPROFILE=home, HOME=home, HTTP_PROXY="http://127.0.0.1:1",
               HTTPS_PROXY="http://127.0.0.1:1", NO_PROXY="127.0.0.1")
    for iteration in range(2):
        with subprocess.Popen([exe, "serve"], env=env, cwd=Path(exe).parent, stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as server:
            try:
                deadline = monotonic() + 90
                while True:
                    if server.poll() is not None:
                        raise RuntimeError("Disposable Ollama server exited during startup")
                    try:
                        found = models.installed_models()
                        break
                    except OSError:
                        if monotonic() > deadline:
                            raise
                        sleep(.2)
                available = [tag for tag in TAGS if "ollama:" + tag in found]
                if not available or "ollama:nomic-embed-text:latest" in found:
                    raise RuntimeError("Missing local Qwen chat models or unexpected embedding tag")
                if iteration:
                    if available != previous:
                        raise RuntimeError("Changed model list after restart")
                    print("Discovery recovered after restart")
                    continue
                previous = available
                for tag in ([] if discovery_only else available):
                    args, options = models.model_command("ollama:" + tag, None)
                    if options["env"]["OLLAMA_HOST"] != env["OLLAMA_HOST"]:
                        raise RuntimeError("Launcher did not select the disposable server")
                    # Only launch a known installed tag. Refuse a missing or cloud tag.
                    if "ollama:" + tag not in models.installed_models():
                        raise RuntimeError("Model disappeared before launch")
                    result = subprocess.run(args + ["Reply only OK. /no_think"], cwd=home, env=env,
                                            stdin=subprocess.DEVNULL, capture_output=True, timeout=90)
                    if result.returncode or not result.stdout.strip():
                        raise RuntimeError(f"{tag} failed to generate a local response")
                    print(f"{tag} generated a local response", flush=True)
                    subprocess.run([exe, "stop", tag], env=env, cwd=home,
                                   capture_output=True, check=True, timeout=15)
            finally:
                server.terminate()
                server.wait(timeout=10)
        try:
            models.installed_models()
        except OSError:
            print("Stopped server reported unavailable")
        else:
            raise RuntimeError("Unexpected response from stopped server")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--discovery-only", action="store_true")
    args = parser.parse_args()
    exe = shutil.which("ollama.exe")
    if not exe:
        raise SystemExit("Install native Ollama first")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with TemporaryDirectory() as home, patch.object(models, "OLLAMA_PORT", port):
        verify(exe, home, port, args.discovery_only)
