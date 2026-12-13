from pathlib import Path
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from cdesk.__main__ import Picker
from cdesk.sessions import Session


class PickerTest(IsolatedAsyncioTestCase):
    async def test_search(self):
        items = [Session("1", Path("alpha"), "one"), Session("2", Path("beta"), "[two]")]
        with patch("cdesk.__main__.recent", return_value=items):
            app = Picker()
            async with app.run_test() as pilot:
                await pilot.press("b", "e", "enter")
            self.assertEqual(app.return_value, items[1])

    async def test_empty(self):
        with patch("cdesk.__main__.recent", return_value=[]):
            async with Picker().run_test() as pilot:
                await pilot.press("enter", "f5", "escape")
