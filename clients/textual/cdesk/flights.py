"""On-demand, local Flight Recorder browser."""
import asyncio
import sqlite3

from rich.text import Text
from textual import work
from textual.screen import ModalScreen
from textual.widgets import Footer, OptionList, Static

from . import recorder
from .models import Models


def timestamp(value):
    return value[:19].replace("T", " ")


def describe(event):
    kind = event["kind"]
    fields = event["fields"]
    if fields.get("stage") == "git":
        return Text(f"{timestamp(event['time'])}   Git snapshot unavailable")
    values = []
    for key, value in fields.items():
        if key == "rss_bytes":
            values.append(f"Memory {value / 2**20:.2f} MiB")
        elif key == "cost_usd":
            values.append(f"USD {value}")
        elif key == "head":
            values.append(str(value)[:12])
        else:
            values.append(f"{key.replace('_', ' ')} {value}")
    return Text(f"{timestamp(event['time'])}   {kind.upper():8}   " + "   ".join(values))


def summary(events):
    usage = {}
    resources = {}
    peak = None
    for event in events:
        fields = event["fields"]
        if event["kind"] in ("usage", "window"):
            usage.update(fields)
        elif event["kind"] == "resource":
            resources.update(fields)
            if "rss_bytes" in fields:
                peak = max(peak or 0, fields["rss_bytes"])
    cost = f"USD {usage['cost_usd']}" if "cost_usd" in usage else "unknown"
    if "cost_usd" not in usage and "estimated_cost_usd" in usage:
        cost = f"estimated USD {usage['estimated_cost_usd']}"
    cpu = f"{resources['cpu_ms']} ms" if "cpu_ms" in resources else "unknown"
    memory = f"{peak / 2**20:.2f} MiB" if peak is not None else "unknown"
    return (f"Reported tokens   in {usage.get('input_tokens', '?')}   out {usage.get('output_tokens', '?')}"
            f"   Cost {cost}   Context {usage.get('context_used', '?')} / {usage.get('context_limit', '?')}\n"
            f"Direct process   CPU {cpu}   Peak sampled memory {memory}")


class ConfirmDelete(ModalScreen):
    BINDINGS = [("escape", "cancel", "Cancel"), ("n", "cancel", "Cancel"), ("y", "yes", "Delete")]

    def __init__(self, label):
        super().__init__()
        self.label = label

    def compose(self):
        yield Static(f"Delete this local recording?\n{self.label}\n"
                     "Exported copies will remain.   Y delete   Esc cancel", markup=False)

    def action_yes(self):
        self.dismiss(True)

    def action_cancel(self):
        self.dismiss(False)


class Flights(ModalScreen):
    BINDINGS = [
        ("f6", "failure", "Next failure"), ("n", "new", "Record model"), ("f2", "shell", "Record shell"),
        ("e", "export", "Export JSON"), ("delete", "remove", "Delete"),
        ("f5", "reload", "Refresh"), ("escape", "back", "Back"),
    ]
    DEFAULT_CSS = """
    Flights { background: $surface; }
    Flights OptionList { height: 1fr; }
    Flights Static { height: auto; }
    Flights #flight-heading { background: $primary; color: $text-primary; }
    ConfirmDelete { align: center middle; }
    ConfirmDelete Static { width: 70; max-width: 96%; height: auto; padding: 1; background: $surface; }
    """
    INTRO = ("N record a model   |   F2 record a shell   |   Enter inspect\n"
             "Foreground runs only. Git snapshots at start and end. Direct process samples.\n"
             "Recorded Claude launches request tool hooks for this run only.\n"
             "Usage hooks are optional. No terminal text or agent arguments are stored.")

    def __init__(self):
        super().__init__()
        self.rows = []
        self.current = None
        self.busy = False

    def compose(self):
        yield Static("Flight Recorder", id="flight-heading", markup=False)
        yield Static(self.INTRO, id="flight-summary", markup=False)
        yield OptionList()
        yield Static(id="flight-result", markup=False)
        yield Footer()

    def on_mount(self):
        self.action_reload()

    def selected(self):
        if self.current:
            return self.current
        index = self.query_one(OptionList).highlighted
        if index is not None and index < len(self.rows):
            return self.rows[index]

    def label(self, row):
        return f"{timestamp(row['time'])} UTC   {row['client']}   {row['sid'][:8]}"

    def start(self, operation, row=None):
        if not self.busy:
            self.busy = True
            self.query_one("#flight-result", Static).update("Reading local recordings...")
            self.perform(operation, row)

    @work
    async def perform(self, operation, row):
        result = self.query_one("#flight-result", Static)
        options = self.query_one(OptionList)
        heading = self.query_one("#flight-heading", Static)
        overview = self.query_one("#flight-summary", Static)
        try:
            message = ""
            if operation == "export":
                path = await asyncio.to_thread(recorder.export, row["sid"])
                result.update(f"Exported {path}")
                return
            if operation == "delete":
                await asyncio.to_thread(recorder.delete, row["sid"])
                message = "Recording deleted."
            if operation == "inspect":
                snapshot = await asyncio.to_thread(recorder.snapshot, row["sid"])
                events = snapshot["events"]
                self.current = row
                self.failures = [
                    i for i, event in enumerate(events)
                    if event["fields"].get("status") == "failed"
                    or event["fields"].get("stage") == "launch"
                    or event["fields"].get("code", 0) != 0
                ]
                heading.update("Flight Recorder   |   " + self.label(row))
                overview.update(summary(events))
                options.clear_options().add_options([describe(event) for event in events])
                dropped = snapshot["dropped"]
                message = f"{len(events)} events in UTC   |   Esc returns to recordings"
                if dropped:
                    message += f"   |   {dropped} older events omitted"
            else:
                self.rows = await asyncio.to_thread(recorder.summaries)
                self.current = None
                heading.update("Flight Recorder")
                overview.update(self.INTRO)
                options.clear_options().add_options([
                    Text(self.label(item) + ("   Finished" if item["finished"] else "   No exit recorded"))
                    for item in self.rows])
                if not self.rows:
                    message += " No recordings yet."
            if options.option_count:
                options.highlighted = 0
                if not self.current and row:
                    for i, item in enumerate(self.rows):
                        if item["sid"] == row["sid"]:
                            options.highlighted = i
                            break
            options.focus()
            result.update(message.strip() or "Select a recording and press Enter.")
        except (OSError, sqlite3.Error, ValueError) as error:
            result.update(f"Recorder unavailable. {error}   |   F5 retry")
        finally:
            self.busy = False

    def action_failure(self):
        if self.busy or not self.current:
            return
        if not self.failures:
            self.notify("No failures in retained events.")
            return
        options = self.query_one(OptionList)
        current = options.highlighted or 0
        options.highlighted = next((i for i in self.failures if i > current), self.failures[0])

    def action_reload(self):
        self.start("inspect" if self.current else "list", self.selected())

    def on_option_list_option_selected(self, event):
        event.stop()
        if not self.current and event.option_index < len(self.rows):
            self.start("inspect", self.rows[event.option_index])

    def action_new(self):
        if not self.busy:
            self.app.push_screen(Models(), lambda spec: self.dismiss(spec) if spec else None)

    def action_shell(self):
        if not self.busy:
            self.dismiss("shell")

    def action_export(self):
        row = self.selected()
        if row:
            self.start("export", row)

    def action_remove(self):
        row = self.selected()
        if row and not self.busy:
            self.app.push_screen(ConfirmDelete(self.label(row)),
                                 lambda yes: self.start("delete", row) if yes else None)

    def action_back(self):
        if self.current:
            self.start("list", self.current)
        elif not self.busy:
            self.dismiss()
