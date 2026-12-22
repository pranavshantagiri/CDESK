"""Optional multi-terminal screen. Each tab belongs to an independent host."""
import asyncio
import subprocess
from pathlib import Path

from rich.text import Text
from textual import events, work
from textual.binding import Binding
from textual.containers import Horizontal, HorizontalScroll, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Footer, OptionList, Static

from .agent_menu import AgentMenu, COMMAND, Launch
from .persistent import start_host
from .scenery import signature
from .terminal_view import TerminalView
from .terminals import StopHost, hosts


class Workstation(ModalScreen):
    BINDINGS = [Binding("ctrl+right_square_bracket", "detach", "Detach", priority=True, show=False)] + [
        Binding(key, action, description, priority=True)
        for key, action, description in [
            ("alt+m", "agents", "Agents"), ("alt+p", "providers", "Providers"), ("alt+h", "tab_bar", "Tab bar"),
            ("ctrl+delete", "stop_host", "Stop"),
            ("f1", "models", "Models"),
            ("f2", "shell", "Shell"), ("f3", "claude", "Claude"),
            ("f4", "browse", "Hosts"), ("f5", "next_tab", "Next"),
            ("f6", "split", "Split"), ("f7", "swap", "Focus"),
            ("f8", "back", "Back"), ("f9", "detach", "Detach"),
            ("f10", "sidebar", "Sidebar"),
            ("f12", "details", "Details"),
            ("ctrl+o", "trees", "Worktrees"),
        ]
    ]
    CSS = """
    Workstation { background: $background; }
    Workstation #rail { width: 25; max-width: 45%; background: $surface; }
    Workstation #rail-title { background: $primary; color: $text-primary;
        text-style: bold; margin: 0; padding: 0 1; height: 1; }
    Workstation #rail OptionList { border: none; margin: 0; height: 1fr; padding: 0; }
    Workstation #deck { width: 1fr; min-width: 0; }
    Workstation #panes { width: 100%; }
    Workstation #tabs { height: 2; scrollbar-size-horizontal: 1; background: $surface; }
    Workstation #tabs Button { height: 1; min-width: 8; width: auto;
        padding: 0 1; border: none; background: $surface; color: $foreground; }
    Workstation #tabs .selected { background: $primary; color: $text-primary; }
    Workstation #panes { height: 1fr; }
    Workstation #empty { width: 1fr; height: 1fr; content-align: center middle;
        color: $foreground; margin: 0; text-align: center; padding: 0 1; }
    Workstation TerminalView { border: solid $panel; }
    Workstation TerminalView:focus { border: solid $primary; }
    Workstation #status { height: 1; background: $panel; }
    Workstation #agent-switch { height: 1; border: none; min-width: 12; max-width: 55%;
        width: auto; color: $text-primary; background: $primary; padding: 0 1; }
    Workstation #line { width: 1fr; height: 1; background: $panel; color: $foreground;
        padding: 0 1; margin: 0; }
    """

    def __init__(self, exe, profile, host=None):
        super().__init__()
        self.exe = exe
        self.profile = profile
        self.initial = host
        self.initial_tree = None
        self.initial_agent = None
        self.launches = {}
        self.records = {}
        self.views = {}
        self.current = None
        self.pair = []
        self.picking = False
        self.busy = False
        self.polling = False
        self.show_details = True
        self.poll_ticks = 1
        self.skip_ticks = 0

    def compose(self):
        with Horizontal():
            with Vertical(id="rail"):
                yield Static("CDESK   /   Hosts", id="rail-title")
                yield OptionList(id="host-list")
            with Vertical(id="deck"):
                yield HorizontalScroll(id="tabs")
                with Horizontal(id="panes"):
                    yield Static(id="empty")
        with Horizontal(id="status"):
            yield Button("Alt+M   Agent / Model  ^", id="agent-switch")
            yield Static("Loading terminals...", id="line", markup=False)
        yield Footer()

    def empty_state(self):
        text = signature(self.app.theme)
        text.append("\n\n")
        text.append("Alt+M  Agent / Model\n", style="bold " + self.app.theme_variables["accent"])
        text.append("F2  Shell     F3  Claude\n\nEnter  Attach\nCtrl+Delete  Stop")
        self.query_one("#empty", Static).update(text)

    def on_mount(self):
        self.empty_state()
        self.query_one("#host-list").focus()
        self.poll()
        self.set_interval(4, self.refresh_hosts)
        if self.initial:
            self.call_later(self.open_host, self.initial)
        if self.initial_agent:
            self.call_later(self.selected_agent, self.initial_agent)
        if self.initial_tree:
            self.call_later(self.launch_tree, self.initial_tree)

    def on_resize(self, event):
        if self.is_mounted and not self.current:
            self.empty_state()
        if self.is_mounted and self.current and event.size.width < 75:
            self.query_one("#rail").display = False

    def refresh_hosts(self):
        if self.app.screen is not self or not self.query_one("#rail").display:
            return
        if self.skip_ticks:
            self.skip_ticks -= 1
        else:
            self.poll()

    @work(group="hosts")
    async def poll(self):
        if self.polling or self.app.screen is not self:
            return
        self.polling = True
        try:
            rows = await asyncio.to_thread(hosts, self.exe)
            if not self.is_mounted:
                return
            records = {row[0]: row for row in rows}
            self.poll_ticks = 1 if records != self.records else min(4, self.poll_ticks * 2)
            self.skip_ticks = self.poll_ticks - 1
            if records != self.records:
                options = self.query_one(OptionList)
                old = options.highlighted
                previous = list(self.records)
                chosen = previous[old] if old is not None and old < len(previous) else None
                self.records = records
                options.clear_options()
                for host, state, *details in rows:
                    label = Text("● " if state == "running" else "○ ", style="bold " + self.app.theme_variables["success" if state == "running" else "warning"])
                    label.append(f"{details[0] if details else 'Terminal'}  #{host}")
                    if details:
                        label.append(f"\n  {details[1]}\n  {Path(details[2]).name}", style="dim")
                    options.add_option(label)
                if records:
                    options.highlighted = list(records).index(chosen) if chosen in records else 0
            self.status_line()
        except (OSError, ValueError, subprocess.SubprocessError):
            self.skip_ticks = 0
            self.poll_ticks = 1
            self.query_one("#line", Static).update("Could not refresh hosts. Retrying…")
        finally:
            self.polling = False

    def status_line(self):
        if self.busy:
            text = "Starting terminal…"
        elif self.picking:
            text = "Select another host to split   Enter Open   F6 Cancel"
        elif self.current:
            host = self.current
            record = self.records.get(host)
            text = f"#{host}   {self.views[host].state}"
            if self.show_details and record and len(record) > 2:
                text += "   " + "   ·   ".join(record[2:])
        else:
            text = f"{len(self.records)} hosts across all profiles"
            if self.show_details:
                text = f"{self.profile.home.name}   ·   {text}"
        self.query_one("#line", Static).update(text)

    def action_details(self):
        self.show_details = not self.show_details
        self.status_line()

    def show_tab(self, host):
        if self.picking and self.current and host != self.current:
            self.pair = [self.current, host]
        elif host not in self.pair:
            self.pair = []
        self.picking = False
        self.current = host
        active = self.launches.get(host)
        label = "Launch: " + active.label if active else "Agent / Model"
        self.query_one("#agent-switch", Button).label = Text("Alt+M  " + label + "  ^", no_wrap=True)
        self.query_one("#empty").display = not host
        for key, view in self.views.items():
            view.display = key == host or key in self.pair
            self.query_one(f"#tab-{key}").set_class(key == host, "selected")
        if host:
            if self.size.width < 75:
                self.query_one("#rail").display = False
            if self.query_one("#tabs").display:
                self.query_one(f"#tab-{host}").scroll_visible(animate=False)
            self.views[host].focus()
        else:
            self.empty_state()
            self.action_browse()
        self.status_line()

    async def open_host(self, host):
        if host not in self.views:
            view = TerminalView(self.exe, host, id=f"pane-{host}")
            self.views[host] = view
            launch = self.launches.get(host)
            label = f"{launch.label}  #{host}" if launch else f"#{host}"
            await self.query_one("#tabs").mount(Button(Text(label), id=f"tab-{host}"))
            await self.query_one("#panes").mount(view)
        self.show_tab(host)

    async def on_option_list_option_selected(self, event):
        event.stop()
        keys = list(self.records)
        if event.option_index < len(keys):
            await self.open_host(keys[event.option_index])

    def on_button_pressed(self, event):
        event.stop()
        if event.button.id == "agent-switch":
            self.action_agents()
        else:
            self.show_tab(event.button.id.removeprefix("tab-"))

    def action_providers(self):
        if not self.busy:
            from .provider_menu import ProviderMenu
            self.app.push_screen(ProviderMenu(self.profile), self.selected_agent)

    def action_agents(self):
        if self.busy:
            return
        active = self.launches.get(self.current)
        tabs = [(host, self.launches[host].label if host in self.launches else "Terminal")
                for host in self.views if host != self.current]
        command = COMMAND.get(active.client) if active else None
        self.app.push_screen(AgentMenu(self.profile, tabs, command), self.selected_agent)

    def selected_agent(self, choice):
        if isinstance(choice, Launch):
            self.start("model", choice.spec, choice.profile)
        elif choice and choice[0] == "tab":
            self.show_tab(choice[1])
        elif self.current:
            view = self.views[self.current]
            view.focus()
            if choice and choice[0] == "insert":
                if view.state == "running":
                    view.enqueue(choice[1].encode("ascii"))
                else:
                    self.notify("Wait for the client to connect before changing model.")

    def on_descendant_focus(self, event: events.DescendantFocus):
        view = event.widget
        if isinstance(view, TerminalView) and view.host in self.pair and view.host != self.current:
            self.show_tab(view.host)

    def on_terminal_view_state_changed(self, event):
        if event.view.host == self.current:
            self.status_line()

    @work(group="startup")
    async def start(self, kind, value=None, profile=None):
        if self.busy:
            return
        self.busy = True
        self.status_line()
        try:
            profile = profile or self.profile
            host = await asyncio.to_thread(start_host, self.exe, (kind, value), profile)
            if self.is_mounted:
                if kind in ("new", "model"):
                    self.launches[host] = Launch(profile, value or "claude")
                await self.open_host(host)
                self.poll()
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            self.notify(str(error), severity="error")
        finally:
            self.busy = False
            if self.is_mounted:
                self.status_line()

    def action_trees(self):
        from .trees import Trees
        if not self.busy:
            self.app.push_screen(Trees(Path.cwd()), self.launch_tree)

    def launch_tree(self, selection):
        if selection:
            self.start("tree", selection)

    def action_models(self):
        from .models import Models
        self.app.push_screen(Models(), lambda spec: self.start("model", spec) if spec else None)

    def action_shell(self):
        self.start("shell")

    def action_claude(self):
        self.start("new")

    def action_browse(self):
        self.query_one("#rail").display = True
        self.query_one(OptionList).focus()
        self.poll()

    def action_tab_bar(self):
        tabs = self.query_one("#tabs")
        tabs.display = not tabs.display
        if self.current:
            self.views[self.current].focus()

    def action_sidebar(self):
        rail = self.query_one("#rail")
        if rail.display and self.current:
            rail.display = False
            self.show_tab(self.current)
        else:
            self.action_browse()

    def action_next_tab(self):
        if self.current:
            keys = list(self.views)
            self.show_tab(keys[(keys.index(self.current) + 1) % len(keys)])

    def action_split(self):
        if self.pair or self.picking:
            self.pair = []
            self.picking = False
            self.show_tab(self.current)
        elif self.current:
            self.picking = True
            others = [key for key in self.views if key != self.current]
            if others:
                self.show_tab(others[-1])
            else:
                self.action_browse()
                self.status_line()

    def action_swap(self):
        if self.pair:
            self.show_tab(next(key for key in self.pair if key != self.current))
        elif self.current:
            self.show_tab(self.current)

    def action_stop_host(self):
        host = self.current
        options = self.query_one(OptionList)
        if options.has_focus:
            index = options.highlighted
            host = list(self.records)[index] if index is not None and index < len(self.records) else None
        if host:
            self.app.push_screen(StopHost(self.exe, host), self.stopped)

    async def stopped(self, host):
        if not host:
            return
        self.launches.pop(host, None)
        if host == self.current:
            await self.action_detach()
        elif host in self.views:
            if host in self.pair:
                self.pair = []
            await self.views.pop(host).remove()
            await self.query_one(f"#tab-{host}").remove()
        self.poll()

    async def action_detach(self):
        if self.current:
            host = self.current
            other = next((key for key in self.pair if key != host), None)
            self.pair = []
            self.picking = False
            self.current = None
            self.launches.pop(host, None)
            await self.views.pop(host).remove()
            await self.query_one(f"#tab-{host}").remove()
            self.show_tab(other or next(reversed(self.views), None))

    def action_back(self):
        self.dismiss()
