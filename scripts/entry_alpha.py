"""Portable console entrypoint and isolated packaging check."""
import sys

from cdesk.__main__ import Picker, main


async def smoke_test():
    import shutil
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    from cdesk.sessions import Profile
    from cdesk.skins import Skins
    from cdesk.models import Models
    from cdesk.trees import Trees
    from cdesk.workstation import Workstation
    from textual.widgets import Static

    with (
        TemporaryDirectory() as tmp,
        patch("cdesk.__main__.active_profile", return_value=Profile(Path(tmp), None)),
        patch("cdesk.__main__.shortcuts", return_value={}),
        patch("cdesk.__main__.load_skin", return_value="Tokyo Night Storm"),
        patch("cdesk.models.installed_models", return_value={"ollama:fixture": "Installed fixture"}),
        patch("cdesk.workstation.hosts", return_value=[]),
    ):
        app = Picker()
        async with app.run_test() as pilot:
            await pilot.press("f2")
            if not isinstance(app.screen, Skins):
                raise RuntimeError("Skins did not load")
            await pilot.press("escape", "f8")
            if not isinstance(app.screen, Workstation):
                raise RuntimeError("Workstation did not load. Check sibling cdeskd.exe.")
            await pilot.press("f1", "f5")
            await app.workers.wait_for_complete()
            if not isinstance(app.screen, Models) or next(iter(app.screen.choices)) != "ollama:fixture":
                raise RuntimeError("Local model discovery did not load")
            if not shutil.which("ollama.exe"):
                await pilot.press("enter")
                if not isinstance(app.screen, Models) or "Install ollama.exe" not in str(
                        app.screen.query_one("#feedback", Static).content):
                    raise RuntimeError("Missing Ollama did not show an installation hint")
            await pilot.press("escape", "f11")
            await app.workers.wait_for_complete()
            if not isinstance(app.screen, Trees):
                raise RuntimeError("Worktree manager did not load")
            await pilot.press("escape", "f8", "escape")
    print("CDESK portable smoke test passed.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--smoke-test"]:
        import asyncio
        asyncio.run(smoke_test())
    else:
        main()
