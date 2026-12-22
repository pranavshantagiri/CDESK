"""Named OpenAI-compatible routes for one OpenCode child at a time."""
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit


def config_path():
    return Path.home() / ".cdesk" / "providers.json"


def endpoint(url):
    if not re.fullmatch(r"https?://[A-Za-z0-9._:/\[\]-]{1,512}", url):
        raise ValueError("Use a base URL without credentials, query or fragment.")
    parsed = urlsplit(url)
    if not parsed.hostname or parsed.port == 0 or parsed.netloc.endswith(":"):
        raise ValueError("Check the hostname and port.")
    if parsed.scheme == "http" and parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Use HTTPS for remote providers.")
    return url.rstrip("/")


def definition(alias, url, model, key):
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", alias):
        raise ValueError("Use a short lowercase name with letters, digits or hyphens.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:+/-]{0,140}", model) or model.endswith("/"):
        raise ValueError("Enter a model ID from your provider.")
    if key and not re.fullmatch(r"[A-Z][A-Z0-9_]{0,70}_(KEY|TOKEN)", key):
        raise ValueError("Use a variable name ending in _KEY or _TOKEN. Never paste a secret.")
    return {"url": endpoint(url), "model": model, "key": key}


def load():
    try:
        with config_path().open("rb") as stream:
            raw = stream.read(256 * 1024 + 1)
    except FileNotFoundError:
        return {}
    try:
        if len(raw) > 256 * 1024:
            raise ValueError
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError
        return {name: definition(name, **entry) for name, entry in data.items()}
    except (TypeError, ValueError, RecursionError):
        raise ValueError("Check ~/.cdesk/providers.json. No entries changed.") from None


def update(alias, entry, previous=None):
    entries = load()
    if entries.get(alias) != previous:
        raise ValueError("Name taken or changed. Reopen Providers or choose another name.")
    if entry is None:
        del entries[alias]
    else:
        entries[alias] = definition(alias, **entry)
    payload = json.dumps(entries, indent=2).encode()
    if len(payload) > 256 * 1024:
        raise ValueError("Provider file full. Remove an entry first.")
    path = config_path()
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        temp.write_bytes(payload)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def environment(model):
    provider, _, name = model.partition("/")
    alias = provider.removeprefix("cdesk-")
    route = load().get(alias)
    if not route or route["model"] != name:
        raise ValueError("Unknown saved model. Check Alt+P.")
    if os.environ.get("OPENCODE_CONFIG_CONTENT"):
        raise ValueError("OpenCode inline config already set. Use a separate shell for this route.")
    options = {"baseURL": route["url"]}
    key = route["key"]
    if key:
        if not os.environ.get(key, "").strip():
            raise ValueError(f"Set {key} before starting CDESK, then try again.")
        options["apiKey"] = "{env:" + key + "}"
    config = {"provider": {provider: {
        "npm": "@ai-sdk/openai-compatible", "name": alias,
        "options": options, "models": {name: {"name": name}},
    }}}
    return dict(os.environ, OPENCODE_CONFIG_CONTENT=json.dumps(config))
