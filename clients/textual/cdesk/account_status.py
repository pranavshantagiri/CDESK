"""Optional, profile-local Claude sign-in check. Return only fixed labels."""
import json
import os
from pathlib import Path
import shutil
import subprocess

from .sessions import Profile


AUTH_OVERRIDES = (
    "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
    "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR",
    "CLAUDE_CODE_API_KEY_FILE_DESCRIPTOR", "CLAUDE_CODE_USE_BEDROCK",
    "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY",
)


def sign_in_status(profile: Profile) -> str:
    """Ask native Claude about this directory, bypassing launcher overrides."""
    env = dict(os.environ, CLAUDE_CONFIG_DIR=str(profile.home.absolute()))
    if any(env.get(key) for key in AUTH_OVERRIDES):
        return "Unknown · Authentication override in shell"
    exe = shutil.which("claude.exe")
    if not exe or Path(exe).name.lower() != "claude.exe":
        return "Unknown · Missing claude.exe"
    try:
        result = subprocess.run(
            [exe, "auth", "status", "--json"], env=env, shell=False,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=10,
        )
        data = json.loads(result.stdout)
        if isinstance(data, dict):
            if result.returncode == 0 and data.get("loggedIn") is True:
                return "Signed in"
            if result.returncode in (0, 1) and data.get("loggedIn") is False:
                return "Signed out"
    except subprocess.TimeoutExpired:
        return "Unknown · Check timed out"
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError):
        pass
    return "Unknown · Could not verify sign-in"
