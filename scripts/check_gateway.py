"""Exercise a real Windows OpenCode client against a synthetic localhost model."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "clients/textual"))
from cdesk import gateways
from cdesk.models import model_command
from cdesk.provider_menu import presets


class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if (self.path != "/v1/chat/completions" or request.get("model") != "example"
                or self.headers.get("Authorization") != "Bearer fixture"):
            self.send_error(400)
            return
        self.server.valid += 1
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for delta, reason in [({"role": "assistant", "content": "LOCAL_FIXTURE_OK"}, None), ({}, "stop")]:
            chunk = {"id": "chatcmpl-1", "object": "chat.completion.chunk", "created": 1,
                     "model": "example", "choices": [{"index": 0, "delta": delta, "finish_reason": reason}]}
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")


def main():
    exe = model_command("opencode", None)[0][0]
    with HTTPServer(("127.0.0.1", 0), Fixture) as server, TemporaryDirectory() as folder:
        server.valid = 0
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT")}
        env.update({k: folder for k in ("USERPROFILE", "HOME", "LOCALAPPDATA", "APPDATA", "TEMP", "TMP",
                                        "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME")})
        env.update(PATH=str(Path(env["SYSTEMROOT"]) / "System32"), OPENCODE_DISABLE_AUTOUPDATE="true",
                   OPENCODE_DISABLE_MODELS_FETCH="true", OPENCODE_DISABLE_DEFAULT_PLUGINS="true", NEON_AI_GATEWAY_TOKEN="fixture",
                   FREELLMAPI_API_KEY="fixture")
        url = f"http://127.0.0.1:{server.server_port}/v1"
        with (patch.dict(os.environ, env, clear=True),
              patch("cdesk.gateways.config_path", return_value=Path(folder) / "providers.json"),
              patch("cdesk.models.shutil.which", return_value=exe)):
            launches = []
            for title in ("FreeLLMAPI", "Neon AI Gateway"):
                alias, _, _, key = presets()[title]
                gateways.update(alias, gateways.definition(alias, url, "example", key))
                launches.append((alias, model_command(f"opencode:cdesk-{alias}/example", None)))
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            for alias, (argv, opts) in launches:
                server.valid = 0
                result = subprocess.run([exe, "run", "--pure", *argv[1:], "reply hello"],
                                        cwd=folder, **opts, timeout=45, capture_output=True)
                if result.returncode or b"LOCAL_FIXTURE_OK" not in result.stdout or not server.valid:
                    sys.exit("OpenCode did not complete the local gateway check.")
                print(alias, "received a streamed reply from the loopback fixture.")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
