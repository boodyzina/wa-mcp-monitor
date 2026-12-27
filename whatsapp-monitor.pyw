from monitor_controller import MonitorController, run_uninstall
import ctypes
from ctypes import wintypes
from dataclasses import dataclass
from datetime import datetime
import http.client
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
from time import monotonic
import tkinter as tk
from tkinter import messagebox
from uuid import uuid4

from whatsapp_setup import DATA_HOME, SERVER_HASH, checksum, install, installed_runtime
from whatsapp_tray import TrayIcon, open_running_monitor

ADDRESS = "127.0.0.1"
PORT = 18457
HIDDEN = subprocess.CREATE_NO_WINDOW
WINDOW_TITLE = "WA MCP"
STARTUP_TIMEOUT = 35
STARTED = monotonic()


def milestone(event):
    """Keep local timings only. Never record requests, errors, or account details."""
    if not installed_runtime():
        return
    path = DATA_HOME / "startup.log"
    try:
        if path.exists() and path.stat().st_size > 32768:
            path.replace(DATA_HOME / "startup.previous.log")
        with path.open("a", encoding="utf-8") as log:
            log.write(f"{datetime.now():%Y-%m-%d %H:%M:%S.%f} +{monotonic()-STARTED:.3f}s {event}\n")
    except OSError:
        pass


def unseal_token(path):
    # Windows PowerShell's ConvertFrom-SecureString stores a hex DPAPI blob.
    class Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("pointer", ctypes.c_void_p)]

    sealed = bytes.fromhex(path.read_text(encoding="utf-8-sig"))
    buffer = ctypes.create_string_buffer(sealed)
    data = Blob(len(sealed), ctypes.addressof(buffer))
    plain = Blob()
    decrypt = ctypes.WinDLL("crypt32", use_last_error=True).CryptUnprotectData
    decrypt.argtypes = [ctypes.POINTER(Blob)] + [ctypes.c_void_p] * 4 + [wintypes.DWORD, ctypes.POINTER(Blob)]
    decrypt.restype = wintypes.BOOL
    free = ctypes.WinDLL("kernel32").LocalFree
    free.argtypes = [ctypes.c_void_p]
    free.restype = ctypes.c_void_p
    if not decrypt(ctypes.byref(data), None, None, None, None, 1, ctypes.byref(plain)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        value = ctypes.string_at(plain.pointer, plain.size).decode("utf-16-le")
        if not re.fullmatch(r"[0-9A-Fa-f]{64}", value):
            raise ValueError("Invalid local credential.")
        return "Bearer " + value
    finally:
        ctypes.memset(plain.pointer, 0, plain.size)
        free(plain.pointer)


def acquire_monitor(show_existing=True):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
    kernel.CreateMutexW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    ctypes.set_last_error(0)
    handle = kernel.CreateMutexW(None, False, r"Local\WhatsAppMCPMonitor")
    error = ctypes.get_last_error()
    if not handle:
        raise ctypes.WinError(error)
    if error != 183:
        return kernel, handle

    kernel.CloseHandle(handle)
    if not show_existing or open_running_monitor():
        return None
    desktop = ctypes.WinDLL("user32")
    desktop.FindWindowW.argtypes = (wintypes.LPCWSTR, wintypes.LPCWSTR)
    desktop.FindWindowW.restype = wintypes.HWND
    desktop.ShowWindow.argtypes = (wintypes.HWND, ctypes.c_int)
    desktop.SetForegroundWindow.argtypes = (wintypes.HWND,)
    window = desktop.FindWindowW(None, WINDOW_TITLE)
    if window:
        desktop.ShowWindow(window, 9)
        desktop.SetForegroundWindow(window)
    return None


def interrupt_console(pid):
    console = ctypes.WinDLL("kernel32", use_last_error=True)
    if not console.AttachConsole(pid):
        return False
    try:
        attached = (ctypes.c_uint32 * 8)()
        count = console.GetConsoleProcessList(attached, len(attached))
        if count != 2 or set(attached[:count]) != {pid, os.getpid()}:
            return False
        return bool(console.SetConsoleCtrlHandler(None, True) and console.GenerateConsoleCtrlEvent(0, 0))
    finally:
        console.FreeConsole()


@dataclass(frozen=True)
class Snapshot:
    service: str = "Stopped"
    whatsapp: str = "Unavailable"
    mcp: str = "Unavailable"
    qr: bytes | None = None
    owned: bool = False
    hint: str = ""
    retryable: bool = False


class Bridge:
    def __init__(self, data_home=DATA_HOME, port=PORT):
        self.data_home = data_home
        self.port = port
        self.process = None
        self.authorization = None
        self.session = None
        self.protocol = None
        self.qr_requested = False
        self.unreachable_since = None

    def load_authorization(self):
        if self.authorization is None:
            self.authorization = unseal_token(self.data_home / "token.dpapi")
        return self.authorization

    def request(self, method, path, *, body=None, authenticated=False, session=False):
        headers = {"Accept": "application/json, text/event-stream, image/png"}
        if authenticated:
            headers["Authorization"] = self.load_authorization()
        if session and self.session:
            headers["Mcp-Session-Id"] = self.session
            headers["MCP-Protocol-Version"] = self.protocol
        if body is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(body).encode("utf-8")
        connection = http.client.HTTPConnection(ADDRESS, self.port, timeout=2)
        try:
            connection.request(method, path, body=body, headers=headers)
            reply = connection.getresponse()
            content = reply.read(256 * 1024 + 1)
            if len(content) > 256 * 1024:
                raise ValueError("Unexpected local response size.")
            return reply.status, reply.headers, content
        finally:
            connection.close()

    def rpc(self, method, params=None, notification=False):
        request = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            request["params"] = params
        if not notification:
            request["id"] = 1
        status, headers, content = self.request("POST", "/mcp", body=request, authenticated=True, session=True)
        if notification and status == 202:
            return {}, headers
        if status != 200:
            raise ValueError("The MCP request was rejected.")
        if headers.get_content_type() == "text/event-stream":
            content = next(line[5:] for line in content.splitlines() if line.startswith(b"data:"))
        result = json.loads(content)["result"]
        if result.get("isError"):
            raise ValueError("The MCP status tool failed.")
        return result, headers

    def connection_status(self):
        if not self.session:
            init, headers = self.rpc("initialize", {
                "protocolVersion": "2025-11-25", "capabilities": {},
                "clientInfo": {"name": "whatsapp-mcp-monitor", "version": "1.0"},
            })
            if init["serverInfo"]["name"] != "whatsapp-mcp":
                raise ValueError("An unexpected service is using the local port.")
            self.session = headers.get("Mcp-Session-Id")
            self.protocol = init["protocolVersion"]
            self.rpc("notifications/initialized", notification=True)
        result, _ = self.rpc("tools/call", {"name": "connection_status", "arguments": {}})
        status = result["structuredContent"]
        if status.get("connected") and status.get("logged_in"):
            return "Connected"
        if status.get("pairing"):
            return "Waiting for scan"
        if status.get("jid") or status.get("logged_in"):
            return "Reconnecting"
        return "Link required"

    def check(self):
        owned = self.process is not None and self.process.poll() is None
        try:
            status, _, content = self.request("GET", "/healthz")
        except OSError:
            self.session = None
            if owned:
                now = monotonic()
                if self.unreachable_since is None:
                    self.unreachable_since = now
                if now - self.unreachable_since < STARTUP_TIMEOUT:
                    return Snapshot(service="Starting", owned=True)
                self.stop_process()
                return Snapshot(hint="The local endpoint timed out during startup.", retryable=True)
            if self.process is not None:
                self.process = None
                return Snapshot(hint="The server exited. Check your internet connection and try again.", retryable=True)
            return Snapshot()
        self.unreachable_since = None
        if (status, content.strip()) not in {(200, b"ok"), (200, b"pairing"), (503, b"not logged in to WhatsApp")}:
            return Snapshot(service="Unexpected response", owned=owned)
        try:
            account = self.connection_status()
        except (OSError, ValueError, KeyError, StopIteration, http.client.HTTPException, subprocess.SubprocessError):
            self.session = None
            self.authorization = None
            return Snapshot(service="Running", mcp="Check failed", owned=owned,
                            hint="The local server answered, but the authenticated MCP check failed.")
        qr = None
        if account == "Waiting for scan" and self.qr_requested:
            status, headers, content = self.request("GET", "/pair", authenticated=True)
            if (status == 200 and headers.get_content_type() == "image/png"
                    and content.startswith(b"\x89PNG\r\n\x1a\n")
                    and content[16:24] == b"\x00\x00\x02\x00\x00\x00\x02\x00"):
                qr = content
        if account == "Connected":
            self.qr_requested = False
        return Snapshot("Running", account, "Verified", qr, owned)

    def start(self):
        if self.process is not None and self.process.poll() is None:
            return self.check()
        # A free port needs no HTTP probe. Windows can spend two seconds
        # retrying a TCP connection to a server we have not launched yet.
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                probe.bind((ADDRESS, self.port))
        except OSError:
            state = self.check()
            if state.service != "Stopped":
                return state
        if not (self.data_home / "data").is_dir():
            raise OSError("The private archive folder is unavailable.")
        if checksum(self.data_home / "whatsapp-mcp.exe") != SERVER_HASH:
            raise ValueError("Server integrity check failed.")
        env = {key: value for key, value in os.environ.items()
               if not key.upper().startswith("WHATSAPP_MCP_")
               and key.upper() not in {"HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "DATABASE_URL"}}
        env.update(WHATSAPP_MCP_TOKEN=self.load_authorization().split(" ", 1)[1],
                   WHATSAPP_MCP_ADDR=f"{ADDRESS}:{self.port}", DATABASE_URL="sqlite://data/whatsapp.db",
                   WHATSAPP_MCP_VIDEO_DIR=str(self.data_home / "Video Downloads"))
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = subprocess.SW_HIDE
        self.process = subprocess.Popen(
            [self.data_home / "whatsapp-mcp.exe"], cwd=self.data_home, env=env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=startup,
        )
        self.unreachable_since = monotonic()
        milestone("server launched")
        return Snapshot(service="Starting", owned=True)

    def stop_process(self):
        if self.process is not None and self.process.poll() is None:
            command = [sys.executable]
            if not getattr(sys, "frozen", False):
                command.append(__file__)
            command.extend(("--interrupt", str(self.process.pid)))
            try:
                signal = subprocess.run(command, creationflags=HIDDEN, timeout=5, check=False)
                if signal.returncode == 0:
                    self.process.wait(timeout=13)
            except (OSError, subprocess.TimeoutExpired):
                pass
            if self.process.poll() is None:
                self.process.terminate()
                self.process.wait(timeout=3)
        self.process = None
        self.session = None
        self.unreachable_since = None

    def stop(self):
        self.stop_process()
        self.qr_requested = False
        return self.check()

    def disconnect(self):
        """Keep the saved link, but leave the service off until Start is chosen."""
        (self.data_home / "connection-paused").touch()
        return self.stop()

    def resume(self):
        (self.data_home / "data").mkdir(exist_ok=True)
        (self.data_home / "connection-paused").unlink(missing_ok=True)
        return self.start()

    def switch_account(self):
        # Never let a fresh WhatsApp link share the previous session or archive.
        state = self.disconnect()
        if state.service != "Stopped":
            return Snapshot(service="Check failed",
                            hint="Exit the other WA MCP server before switching accounts.")
        data = self.data_home / "data"
        archives = self.data_home / "previous-accounts"
        archives.mkdir(exist_ok=True)
        if data.exists():
            data.rename(archives / (datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid4().hex[:8]))
        data.mkdir(exist_ok=True)
        self.qr_requested = True
        return self.resume()

    def relink(self):
        state = self.check()
        if state.whatsapp == "Waiting for scan":
            self.qr_requested = True
            return self.check()
        return state

    def hide_qr(self):
        self.qr_requested = False
        return self.check()


class Monitor(MonitorController):
    def __init__(self, root, bridge, autostart=False):
        super().__init__(root, bridge, Snapshot, milestone, autostart)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--interrupt":
        sys.exit(0 if interrupt_console(int(sys.argv[2])) else 1)
    if sys.argv[1:] == ["--uninstall"]:
        # Windows Settings > Apps > Installed apps runs this.
        app = tk.Tk()
        app.withdraw()
        run_uninstall(app)
        app.destroy()
        sys.exit(0)
    startup = sys.argv[1:] == ["--startup"]
    milestone("sign-in launch" if startup else "manual launch")
    instance = acquire_monitor(show_existing=not startup)
    if instance is not None:
        kernel, handle = instance
        try:
            app = tk.Tk()
            app.withdraw()
            try:
                setup_note = install(lambda: messagebox.askyesno(
                    WINDOW_TITLE, "Start WhatsApp MCP Monitor when you sign in to Windows?\n\n"
                    "It waits in the notification area so your AI agents can reach WhatsApp. "
                    "You can change this any time in Settings.", parent=app))
            except (OSError, ValueError, subprocess.SubprocessError):
                messagebox.showerror(WINDOW_TITLE, "Setup could not finish. Check available disk space and access to your Windows local app-data folder.", parent=app)
                app.destroy()
            else:
                paused = (DATA_HOME / "connection-paused").exists()
                monitor = Monitor(app, Bridge(), autostart=not paused)
                try:
                    monitor.tray = TrayIcon(app, Path(__file__).with_name("whatsapp-monitor.ico"), monitor.show, monitor.close)
                    milestone("tray registered" if monitor.tray.available else "waiting for tray")
                except OSError:
                    pass
                if not startup or monitor.tray is None:
                    monitor.show()
                if setup_note is not None:
                    app.after(200, lambda: messagebox.showwarning(WINDOW_TITLE, setup_note, parent=app))
                app.mainloop()
        finally:
            kernel.CloseHandle(handle)
