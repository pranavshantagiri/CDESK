"""Optional F9 screen: watch and steer Agent Studio workers."""
from datetime import datetime

from rich.text import Text
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Footer, Input, OptionList, Static

from .persistent import daemon_path
from .studio import (GLYPHS, activity, ago, budget_banner, budget_events, channel, department_host, header,
                     last_line, mark, money, order, receipts, studio_path, usage_summary, worker_budget,
                     worker_usd, workers)


class Studio(ModalScreen):
    BINDINGS = [
        Binding("escape", "back", "Back"),
        Binding("p", "order('pause')", "Pause"),
        Binding("r", "order('resume')", "Resume"),
        Binding("s", "stop", "Stop"),
        Binding("e", "redirect", "Redirect"),
        Binding("P", "order_all('pause')", "Pause all"),
        Binding("R", "order_all('resume')", "Resume all"),
        Binding("enter", "open", "Open host", show=False),
    ]
    CSS = """
    Studio { background: $background; }
    Studio #studio-title { background: $primary; color: $text-primary; text-style: bold;
        height: 1; padding: 0 1; margin: 0; }
    Studio #workers { width: 2fr; border: none; border-right: solid $panel; margin: 0; }
    Studio #detail-pane { width: 3fr; padding: 0 1; }
    Studio #detail { margin: 0; }
    Studio #channel { height: auto; max-height: 7; border-top: solid $panel; padding: 0 1; margin: 0; }
    Studio #banner { height: auto; background: red; color: white; text-style: bold; padding: 0 1; margin: 0;
        display: none; }
    Studio #summary { height: 1; padding: 0 1; margin: 0; color: $text-muted; display: none; }
    Studio #redirect { margin: 0; display: none; }
    Studio #studio-line { height: 1; background: $panel; color: $foreground; padding: 0 1; margin: 0; }
    """

    def __init__(self, studio=None):
        super().__init__()
        self.studio = studio or studio_path()
        self.rows = []
        self.confirming = None
        self.stamp = []
        self.summary = {}
        self.budgets = []

    def compose(self):
        yield Static(f"CDESK   /   Studio   ·   {self.studio}", id="studio-title", markup=False)
        yield Static(id="banner", markup=False)
        yield Static(id="summary", markup=False)
        with Horizontal():
            yield OptionList(id="workers")
            with VerticalScroll(id="detail-pane"):
                yield Static(id="detail", markup=False)
        yield Static(id="channel", markup=False)
        yield Input(placeholder="New instructions for this worker. Enter sends, Esc cancels.", id="redirect")
        yield Static(id="studio-line", markup=False)
        yield Footer()

    def on_mount(self):
        self.reload()
        self.query_one("#workers").focus()
        self.set_interval(2, self.tick)

    @property
    def available(self):
        return (self.studio / ".runtime").is_dir()

    @property
    def editing(self):
        return self.query_one("#redirect", Input).display

    def tick(self):
        if self.app.screen is self and not self.editing and self.confirming is None:
            self.reload()

    def current(self):
        index = self.query_one("#workers", OptionList).highlighted
        return self.rows[index] if index is not None and index < len(self.rows) else None

    def reload(self):
        options = self.query_one("#workers", OptionList)
        if not self.available:
            self.rows, self.stamp = [], []
            options.clear_options()
            self.query_one("#detail", Static).update(
                f"Agent Studio not found / no workers yet.\n\nLooked in {self.studio / '.runtime'}.\n"
                "Set path = '...' in ~/.cdesk/studio.toml to use another folder.")
            self.query_one("#channel", Static).update("")
            self.top("", "")
            self.line("Esc Back")
            return
        rows = workers(self.studio)
        self.summary = usage_summary(self.studio)
        self.budgets = budget_events(self.studio)
        self.top(budget_banner(self.budgets), header(rows, self.summary))
        chosen = self.current()
        stamp = [(w, worker_usd(self.studio, w, self.summary)) for w in rows]
        if stamp != self.stamp:
            self.stamp = stamp
            self.rows = rows
            options.clear_options()
            for worker in rows:
                options.add_option(self.label(worker))
            ids = [w.get("id") for w in rows]
            if rows:
                key = chosen.get("id") if chosen else None
                options.highlighted = ids.index(key) if key in ids else 0
        self.show_detail()

    def top(self, banner, summary):
        for name, value in (("banner", banner), ("summary", summary)):
            box = self.query_one(f"#{name}", Static)
            box.update(value)
            box.display = bool(value)

    def label(self, worker):
        state = worker.get("state", "")
        wid = str(worker.get("id", ""))
        text = Text(f"{GLYPHS.get(state, '?')} ", style="bold")
        text.append(wid if len(wid) <= 14 else wid[:8], style="bold")
        for key in ("type", "dept", "project"):
            if worker.get(key):
                text.append(f"  {worker[key]}")
        if worker.get("task"):
            text.append(f"  ·  {str(worker['task'])[:60]}")
        usd = worker_usd(self.studio, worker, self.summary)
        spend = f"   ≈ {money(usd)}" if usd is not None else ""
        text.append(f"\n  {str(worker.get('last_action') or state)[:70]}   {ago(worker.get('last_ts'))}{spend}",
                    style="dim")
        return text

    def show_detail(self):
        worker = self.current()
        detail = self.query_one("#detail", Static)
        if worker is None:
            detail.update("No workers in the last 24 hours.")
            self.query_one("#channel", Static).update("")
            self.line("P Pause all   R Resume all   Esc Back")
            return
        text = Text(f"{worker.get('id')}   {worker.get('state')}   {worker.get('calls', 0)} calls\n",
                    style="bold")
        text.append(f"Task  {worker.get('task') or '-'}\n\n")
        prompt = str(worker.get("prompt") or "").splitlines()[:15]
        if prompt:
            text.append("Prompt\n", style="bold")
            text.append("\n".join(prompt) + "\n\n")
        usd = worker_usd(self.studio, worker, self.summary)
        budget = worker_budget(worker, self.budgets)
        if usd is not None or budget:
            text.append("Budget\n" if budget else "Spend\n", style="bold")
            if usd is not None:
                text.append(f"≈ {money(usd)} API-equivalent   ")
            if budget:
                text.append(f"{budget.get('level')}: {money(budget['usd'])} / {money(budget['limit'])} "
                            f"({budget.get('target') or budget.get('scope')})",
                            style="red" if budget.get("level") == "limit" else "yellow")
            text.append("\n\n")
        proofs = receipts(self.studio, worker)
        if proofs:
            text.append("Receipts\n", style="bold")
            for item in proofs:
                glyph, color = mark(item.get("exit"))
                text.append(f"{glyph} ", style=color)
                text.append(f"{str(item.get('cmd') or '')[:90]}\n")
                if last_line(item.get("out")):
                    text.append(f"    {last_line(item.get('out'))}\n", style="dim")
            text.append("\n")
        events = activity(self.studio, worker.get("id"))
        if events:
            text.append("Activity\n", style="bold")
            for event in events:
                text.append(f"{clock(event.get('ts'))}  {event.get('event', '')}  {event.get('text', '')}\n")
        if worker.get("state") in ("done", "stopped") and worker.get("result"):
            text.append("\nResult\n", style="bold")
            text.append(str(worker["result"]))
        detail.update(text)
        lines = channel(self.studio, worker.get("project"))
        self.query_one("#channel", Static).update("\n".join(
            f"{clock(line.get('ts'))}  {line.get('from', '?')} → {line.get('to', '?')}: {line.get('msg', '')}"
            for line in lines))
        if self.confirming is None and not self.editing:
            hint = "Enter Open host   " if worker.get("kind") == "department" else ""
            self.line(f"p Pause   r Resume   s Stop   e Redirect   P/R All   {hint}Esc Back")

    def line(self, text):
        self.query_one("#studio-line", Static).update(text)

    def on_option_list_option_highlighted(self, event):
        if event.option_list.id == "workers":
            self.show_detail()

    def on_option_list_option_selected(self, event):
        event.stop()
        self.action_open()

    def send(self, target, action, message=""):
        try:
            order(self.studio, target, action, message)
        except (OSError, ValueError) as error:
            self.notify(str(error), severity="error")
            return False
        self.notify(f"{action} → {target}. Takes effect at the next tool call.")
        return True

    def action_order(self, action):
        worker = self.current()
        if worker and not self.editing:
            self.send(worker["id"], action)

    def action_order_all(self, action):
        if self.available and not self.editing:
            self.send("all", action)

    def action_stop(self):
        worker = self.current()
        if worker and not self.editing:
            self.confirming = worker["id"]
            self.line(f"Stop {worker['id']}? y Yes   n No")

    def on_key(self, event):
        if self.confirming is None:
            return
        event.stop()
        event.prevent_default()
        target, self.confirming = self.confirming, None
        if event.key == "y":
            self.send(target, "stop")
        self.show_detail()

    def action_redirect(self):
        if self.current() and not self.editing:
            box = self.query_one("#redirect", Input)
            box.value = ""
            box.display = True
            box.focus()
            self.line("Enter Send redirect   Esc Cancel")

    def close_redirect(self):
        self.query_one("#redirect", Input).display = False
        self.query_one("#workers").focus()
        self.show_detail()

    def on_input_submitted(self, event):
        event.stop()
        worker = self.current()
        if worker and self.send(worker["id"], "redirect", event.value):
            self.close_redirect()

    def action_open(self):
        worker = self.current()
        if not worker or self.editing:
            return
        if worker.get("kind") != "department":
            self.notify("Only department workers run in a terminal host.")
            return
        host = department_host(self.studio, worker)
        if host is None:
            self.notify("No host recorded for this department.", severity="warning")
            return
        exe = daemon_path()
        profile = getattr(self.app, "profile", None)
        try:
            if not exe.is_file() or profile is None:
                raise ModuleNotFoundError(name="cdeskd")
            from .workstation import Workstation
        except ModuleNotFoundError:
            self.notify(f"Host #{host}. Open it with F8 in the picker.", timeout=8)
            return
        self.app.push_screen(Workstation(exe, profile, host))

    def action_back(self):
        if self.editing:
            self.close_redirect()
        else:
            self.dismiss()


def clock(ts):
    try:
        return datetime.fromtimestamp(float(ts)).strftime("%H:%M:%S")
    except (TypeError, ValueError, OSError, OverflowError):
        return "--:--:--"
