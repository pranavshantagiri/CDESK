"""Explicit, single-request check for a CDESK gateway preset. May incur charges."""
import argparse
import http.client
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "clients/textual"))
from cdesk.gateways import definition
from cdesk.provider_menu import presets


def probe(provider, model):
    alias, url, _, key = presets()[provider]
    if not url or not os.environ.get(key, "").strip():
        return "Missing gateway URL or credential"
    try:
        entry = definition(alias, url, model, key)
        target = urlsplit(entry["url"])
        if alias == "neon" and (target.scheme != "https" or not target.hostname.endswith(".neon.tech")):
            return "Expected a Neon project HTTPS gateway"
        connection = (http.client.HTTPSConnection if target.scheme == "https"
                      else http.client.HTTPConnection)(target.hostname, target.port, timeout=30)
        try:
            # Send only this fixed prompt. Never follow redirects, retry or print response bodies.
            payload = {"model": entry["model"], "messages": [{"role": "user", "content": "Reply only OK"}],
                       "max_tokens": 32, "stream": False}
            headers = {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ[key]}
            connection.request("POST", target.path + "/chat/completions", json.dumps(payload), headers)
            response = connection.getresponse()
            if response.status != 200:
                return f"HTTP {response.status}"
            reply = json.loads(response.read(256 * 1024))
            content = reply["choices"][0]["message"]["content"]
            if isinstance(content, str) and content.strip():
                return "Received a chat reply"
            return "Empty reply"
        finally:
            connection.close()
    except (OSError, http.client.HTTPException):
        return "Connection failed"
    except (ValueError, TypeError, KeyError, IndexError, RecursionError):
        return "Invalid request settings or response"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=("FreeLLMAPI", "Neon AI Gateway"))
    parser.add_argument("model")
    parser.add_argument("--live", required=True, action="store_true")
    args = parser.parse_args()
    outcome = probe(args.provider, args.model)
    print(args.provider, outcome)
    sys.exit(outcome != "Received a chat reply")
