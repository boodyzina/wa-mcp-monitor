"""Keep polling and the tray responsive while the on-demand WPF window runs."""
import base64
from collections import deque
from datetime import datetime
import http.client
import json
import os
from pathlib import Path
from queue import Queue, Empty, Full
import subprocess
import sys
from threading import Thread
from tkinter import messagebox

import whatsapp_setup
from whatsapp_setup import client_command, notice_path, startup_status

UNINSTALL_PROMPT = ("Uninstall WhatsApp MCP Monitor?\n\n"
                    "This stops the server, removes the sign-in entry and deletes everything in {folder}, "
                    "including the WhatsApp link and saved messages.\n\n"
                    "Afterwards, log out this PC under Linked devices in WhatsApp on your phone.")


def can_uninstall():
    # The Store edition has no uninstall here: Windows removes packaged apps itself.
    check = getattr(whatsapp_setup, "can_uninstall", None)
    return bool(check and check())


def run_uninstall(parent, confirmed=False):
    """Ask unless the window already did, then start the cleanup. True once it has started."""
    if not can_uninstall():
        return False
    prompt = UNINSTALL_PROMPT.format(folder=whatsapp_setup.DATA_HOME)
    if not confirmed and not messagebox.askyesno("WA MCP", prompt, icon="warning", default="no", parent=parent):
        return False
    try:
        whatsapp_setup.uninstall()
    except (OSError, subprocess.SubprocessError):
        messagebox.showerror("WA MCP", "Could not start the uninstall. Close WA MCP from the tray menu and "
                             "delete " + str(whatsapp_setup.DATA_HOME) + " yourself.", parent=parent)
        return False
    return True


def exchange(proc, outgoing, events):
    """Only UI state crosses the private child pipes. Never pass a bearer token."""
    try:
        with proc.stdin as channel:
            while proc.poll() is None:
                data = outgoing.get()
                if data is None:
                    break
                channel.write(data)
                channel.flush()
    except (OSError, ValueError):
        pass


def listen(proc, events):
    try:
        with proc.stdout as channel:
            for line in channel:
                events.put((proc, line.decode("ascii", "ignore").strip()))
    finally:
        proc.wait()
        events.put((proc, "window_closed"))


class MonitorController:
    def __init__(self, root, bridge, blank, log, autostart):
        self.root = root
        self.log = log
        self.commands, self.replies, self.events = Queue(), Queue(), Queue()
        self.journal = deque(maxlen=80)
        self.record("Monitor started")
        self.pending = 0
        self.closing = False
        self.autostart = autostart
        self.retry_id = self.poll_id = None
        self.retry_delay = 5
        self.window = self.tray = None
        self.checked = ""
        self.busy = ""
        self.want_qr = False
        self.pause_marker = (bridge.data_home / "connection-paused") if hasattr(bridge, "data_home") else None
        self.startup = "loading"
        self.startup_note = ""
        self.state = blank(service="Starting") if autostart else blank()
        self.blank = blank
        self.removable = can_uninstall()
        Thread(target=self.worker, args=(bridge,), daemon=True).start()
        self.submit("start" if autostart else "check")
        root.after(65, self.drain)

    def record(self, text):
        self.journal.appendleft(datetime.now().strftime("%H:%M:%S|") + text)

    def worker(self, bridge):
        while True:
            command = self.commands.get()
            if command.startswith("startup_"):
                mode = command.removeprefix("startup_")
                try:
                    result = startup_status(None if mode == "check" else mode)
                    self.replies.put((command, (result, "")))
                except (OSError, ValueError, subprocess.SubprocessError):
                    self.replies.put((command, ("unavailable", "Could not update or read the Windows startup setting.")))
                continue
            try:
                result = getattr(bridge, "stop" if command == "close" else command)()
            except (OSError, ValueError, KeyError, StopIteration, http.client.HTTPException, subprocess.SubprocessError) as exc:
                owned = bridge.process is not None and bridge.process.poll() is None
                blocked = getattr(exc, "winerror", None) in (577, 1260, 4551)
                hint = ("Windows blocked this launch. Check the publisher and the blocked file in Windows Security."
                        if blocked else "The operation failed. Check the installation and try again.")
                result = self.blank(service="Check failed", hint=hint, owned=owned,
                                    retryable=command in {"start", "resume"} and not owned and not blocked)
            self.replies.put((command, result))
            if command == "close":
                return

    def cancel_timer(self, key):
        token = getattr(self, key)
        if token is not None:
            self.root.after_cancel(token)
            setattr(self, key, None)

    def submit(self, command, manual=False):
        if self.closing and command != "close":
            return
        self.cancel_timer("poll_id")
        if command in {"start", "resume", "disconnect", "switch_account", "close"}:
            self.cancel_timer("retry_id")
            self.autostart = command in {"start", "resume", "switch_account"}
        if command in {"disconnect", "close", "hide_qr"}:
            self.want_qr = False
        if command in {"relink", "switch_account"}:
            self.want_qr = True
        self.pending += 1
        if manual or command in ("start", "close", "stop", "relink"):
            self.busy = command
            self.render()
        self.commands.put(command)

    def schedule_check(self):
        self.poll_id = None
        if not self.pending and not self.closing and self.retry_id is None:
            self.submit("check")

    def retry_start(self):
        self.retry_id = None
        if self.autostart and not self.closing and not self.state.owned:
            self.submit("start")

    def enqueue(self, data):
        try:
            self.outgoing.put_nowait(data)
        except Full:
            try:
                self.outgoing.get_nowait()
            except Empty:
                pass
            self.outgoing.put_nowait(data)

    def show(self):
        if self.closing:
            return
        if self.window is None or self.window.poll() is not None:
            view = Path(__file__).with_name("AZView.exe")
            if not getattr(sys, "frozen", False) and not view.exists():
                view = view.parent / "ui" / "AZView.exe"
            try:
                child = subprocess.Popen([view, "--monitor"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
            except OSError:
                self.window_error()
                return
            self.window = child
            self.outgoing = Queue(maxsize=3)
            Thread(target=exchange, args=(child, self.outgoing, self.events), daemon=True).start()
            Thread(target=listen, args=(child, self.events), daemon=True).start()
        self.render(show=True)

    def window_error(self):
        self.log("interface unavailable")
        messagebox.showerror("WA MCP", "Windows could not open the monitor window. Check the app installation. "
                             "The tray menu is still available.", parent=self.root)

    def render(self, show=False):
        if not self.window or self.window.poll() is not None:
            return
        s = self.state
        packet = dict(service=s.service, wa=s.whatsapp, mcp=s.mcp, owned=s.owned, retry=self.retry_id is not None,
                      startup=self.startup, startup_note=self.startup_note, can_uninstall=self.removable,
                      paused=bool(self.pause_marker and self.pause_marker.exists()),
                      time=self.checked, hint=s.hint, show=show, busy=self.busy, helper=client_command(),
                      events=list(self.journal), qr=base64.b64encode(s.qr).decode() if self.want_qr and s.qr else None)
        self.enqueue((json.dumps(packet, ensure_ascii=True) + "\n").encode("ascii"))

    def handle(self, child, event):
        if child is not self.window or self.closing:
            return
        if event == "window_closed":
            self.window = None
            self.enqueue(None)
            if self.want_qr:
                self.submit("hide_qr")
            if child.returncode:
                self.window_error()
            if not self.tray:
                self.close()
        elif event == "licenses":
            try:
                os.startfile(notice_path())
            except OSError:
                messagebox.showerror("WA MCP", "Could not open the license file.", parent=self.root)
        elif event in {"startup_check", "startup_enable", "startup_disable"}:
            if event != "startup_check":
                self.startup = "loading"
                self.startup_note = ""
                self.render()
            self.commands.put(event)
        elif event == "uninstall":
            # The window asked for confirmation. The cleanup waits for this process to exit.
            if run_uninstall(self.root, confirmed=True):
                self.close()
        elif event == "startup_settings":
            try:
                os.startfile("ms-settings:startupapps")
            except OSError:
                self.startup_note = "Open Windows Settings and find Startup Apps."
                self.render()
        elif event in {"resume", "disconnect", "switch_account", "relink", "hide_qr", "check"}:
            self.submit(event, manual=True)

    def drain(self):
        while not self.events.empty():
            self.handle(*self.events.get_nowait())
        while not self.replies.empty():
            command, state = self.replies.get_nowait()
            if command.startswith("startup_"):
                self.startup, self.startup_note = state
                self.render()
                continue
            self.pending -= 1
            if command == "close":
                if self.tray:
                    self.tray.close()
                if self.window:
                    self.enqueue(None)
                self.root.destroy()
                return
            if self.closing:
                continue
            prev, self.state = self.state, state
            if command == "disconnect" and state.service == "Stopped":
                self.record("Disconnected on this PC")
            if command == "switch_account" and state.service == "Starting":
                self.record("Started a new account session")
            if self.pending == 0:
                self.busy = ""
            self.checked = datetime.now().strftime("%H:%M:%S")
            if prev.service != state.service or not self.journal or len(self.journal)==1:
                self.record("Local server · " + state.service)
                self.log("service " + state.service)
            if state.mcp != prev.mcp:
                self.record("MCP access · " + state.mcp)
            if state.whatsapp != prev.whatsapp:
                self.record("WhatsApp · " + state.whatsapp)
                if state.whatsapp == "Connected":
                    self.log("connection verified")
                    self.want_qr = False
            if state.service == "Running":
                self.retry_delay = 5
            if self.autostart and state.retryable and self.retry_id is None:
                self.retry_id = self.root.after(self.retry_delay * 1000, self.retry_start)
                self.retry_delay = min(self.retry_delay * 2, 60)
            if not self.pending and not self.retry_id:
                self.cancel_timer("poll_id")
                self.poll_id = self.root.after(300 if state.service=="Starting" else 2300, self.schedule_check)
            self.render()
        self.root.after(65, self.drain)

    def close(self):
        if self.closing:
            return
        self.closing = True
        self.log("exit requested")
        self.submit("close")
