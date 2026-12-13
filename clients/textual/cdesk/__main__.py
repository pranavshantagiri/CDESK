import sys

from textual.app import App
from textual.widgets import Footer, Header, Static


class WorkspaceView(App):
    TITLE = "CDESK / Workspace checks"
    BINDINGS = [("q", "quit", "Quit")]
    CSS = """
    Screen { background: #24283b; }
    #roots { border: round #7aa2f7; margin: 1 2; padding: 1; color: #9ece6a; }
    """

    def __init__(self, report):
        super().__init__()
        self.report = report

    def compose(self):
        yield Header()
        yield Static(self.report, markup=False, id="roots")
        yield Footer()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Pass the output of cdesk check as arguments.")
    WorkspaceView("\n".join(sys.argv[1:])).run()
