from importlib.machinery import SourceFileLoader
import importlib.util
from pathlib import Path
import sys
from time import monotonic
from types import SimpleNamespace
import tkinter as tk


source = SourceFileLoader("whatsapp_monitor", str(Path(__file__).with_name("whatsapp-monitor.pyw")))
spec = importlib.util.spec_from_loader(source.name, source)
monitor = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = monitor
source.exec_module(monitor)


class FlakyStartup:
    process = None
    starts = 0

    def start(self):
        self.starts += 1
        if self.starts == 1:
            raise OSError("Simulated temporary credential failure")
        return self.check()

    def check(self):
        return monitor.Snapshot("Running", "Connected", "Verified")

    def stop(self):
        return monitor.Snapshot()


def request_unavailable(*args, **kwargs):
    raise ConnectionRefusedError


bridge = monitor.Bridge()
bridge.process = SimpleNamespace(poll=lambda: None)
bridge.request = request_unavailable
bridge.unreachable_since = monotonic() - monitor.STARTUP_TIMEOUT - 1
stopped = []
bridge.stop_process = lambda: stopped.append(True)
result = bridge.check()
assert stopped == [True] and result.retryable and not result.owned
print("Verified startup watchdog recovers a server that never opens its local port.", flush=True)

app = tk.Tk()
app.withdraw()
fixture = FlakyStartup()
interface = monitor.Monitor(app, fixture, autostart=True)
states = []


def inspect():
    if interface.retry_id is not None:
        states.append("scheduled")
    if fixture.starts == 2 and interface.state.whatsapp == "Connected":
        states.append("recovered")
        interface.close()
        return
    app.after(50, inspect)


app.after(50, inspect)
app.after(8500, app.destroy)
app.mainloop()
assert "scheduled" in states and "recovered" in states and fixture.starts == 2
print("Verified the app starts the server automatically and retries a temporary credential failure without a click.")
