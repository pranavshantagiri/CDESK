from unittest import IsolatedAsyncioTestCase
from cdesk.__main__ import WorkspaceView


class ViewTest(IsolatedAsyncioTestCase):
    async def test_report_and_quit(self):
        app = WorkspaceView("OK  [demo]")
        async with app.run_test() as pilot:
            self.assertIn("[demo]", str(app.query_one("#roots").render()))
            await pilot.press("q")
