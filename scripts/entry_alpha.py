"""Portable console entrypoint and isolated packaging check."""
import sys

from cdesk.__main__ import Picker, main


async def smoke_test():
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    from cdesk.sessions import Profile
    from cdesk.skins import Skins
    from cdesk.workstation import Workstation

    with (
        TemporaryDirectory() as tmp,
        patch("cdesk.__main__.active_profile", return_value=Profile(Path(tmp), None)),
        patch("cdesk.__main__.shortcuts", return_value={}),
        patch("cdesk.__main__.load_skin", return_value="Tokyo Night Storm"),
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
            await pilot.press("f8", "escape")
    print("CDESK portable smoke test passed.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--smoke-test"]:
        import asyncio
        asyncio.run(smoke_test())
    else:
        main()
