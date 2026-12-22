"""Refresh the Scoop manifest from GitHub metadata for a published stable build."""
import json
import re
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError

REPO = "https://github.com/pranavshantagiri/CDESK"
LATEST = "https://api.github.com/repos/pranavshantagiri/CDESK/releases/latest"
DEST = Path(__file__).resolve().parents[1] / "cdesk.json"


def manifest(release, current=None, preview=False):
    tag = release["tag_name"]
    def order(version):
        match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-alpha\.([1-9]\d*))?", version)
        if not match:
            raise ValueError("Invalid release version")
        major, minor, patch, alpha = match.groups()
        return int(major), int(minor), int(patch), alpha is None, int(alpha or 0)

    if release["draft"] or not tag.startswith("v"):
        raise ValueError("Expected a published release tag")
    candidate = order(tag[1:])
    if release["prerelease"] != (not candidate[3]) or (release["prerelease"] and not preview):
        raise ValueError("Unexpected release channel")
    if current and candidate < order(current):
        raise ValueError("Refusing a version downgrade")
    asset, = [a for a in release["assets"] if a["name"] in
              ("CDESK-windows-x64.zip", "CDESK-Early-Alpha-windows-x64.zip")]
    digest = asset.get("digest") or ""
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError("Expected a SHA-256 asset digest")
    return {
        "version": tag[1:],
        "description": "Terminal workspace for coding agents on Windows",
        "homepage": REPO,
        "architecture": {"64bit": {
            "url": f"{REPO}/releases/download/{tag}/{asset['name']}",
            "hash": digest[7:]}},
        "extract_dir": "cdesk-ui",
        "bin": [["cdesk-ui.exe", "cdesk"]],
    }


def refresh():
    try:
        with urlopen(LATEST, timeout=15) as response:
            release = json.load(response)
    except HTTPError as error:
        if error.code != 404:
            raise
        print("No stable release. Keeping the current manifest.")
        return
    result = manifest(release, json.loads(DEST.read_text())["version"])
    DEST.write_text(json.dumps(result, indent=4) + "\n", encoding="utf8")


if __name__ == "__main__":
    refresh()
