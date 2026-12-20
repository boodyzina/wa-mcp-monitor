import ctypes as c
from ctypes import wintypes as w
from collections import deque


WINDOW_CLASS = "AZDigitalWhatsAppMCPTray"
CALLBACK = 0x8001
OPEN = 0x8002
ICON_ID = 1

user = c.WinDLL("user32", use_last_error=True)
shell = c.WinDLL("shell32", use_last_error=True)
kernel = c.WinDLL("kernel32", use_last_error=True)
WNDPROC = c.WINFUNCTYPE(c.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)


class WindowClass(c.Structure):
    _fields_ = [
        ("style", w.UINT), ("callback", WNDPROC), ("class_extra", c.c_int), ("window_extra", c.c_int),
        ("module", w.HINSTANCE), ("icon", w.HANDLE), ("cursor", w.HANDLE), ("background", w.HANDLE),
        ("menu", w.LPCWSTR), ("name", w.LPCWSTR),
    ]


class Notification(c.Structure):
    _fields_ = [
        ("size", w.DWORD), ("window", w.HWND), ("id", w.UINT), ("flags", w.UINT), ("message", w.UINT),
        ("icon", w.HANDLE), ("tip", w.WCHAR * 128), ("state", w.DWORD), ("state_mask", w.DWORD),
        ("info", w.WCHAR * 256), ("version", w.UINT), ("info_title", w.WCHAR * 64),
        ("info_flags", w.DWORD), ("guid", c.c_ubyte * 16), ("balloon_icon", w.HANDLE),
    ]


def signature(library, name, result, *arguments):
    function = getattr(library, name)
    function.restype, function.argtypes = result, arguments
    return function


module_handle = signature(kernel, "GetModuleHandleW", w.HMODULE, w.LPCWSTR)
register = signature(user, "RegisterClassW", w.WORD, c.POINTER(WindowClass))
create_window = signature(user, "CreateWindowExW", w.HWND, w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD,
                          c.c_int, c.c_int, c.c_int, c.c_int, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID)
default_window = signature(user, "DefWindowProcW", c.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
load_image = signature(user, "LoadImageW", w.HANDLE, w.HINSTANCE, w.LPCWSTR, w.UINT, c.c_int, c.c_int, w.UINT)
notify_icon = signature(shell, "Shell_NotifyIconW", w.BOOL, w.DWORD, c.POINTER(Notification))
register_message = signature(user, "RegisterWindowMessageW", w.UINT, w.LPCWSTR)
find_window = signature(user, "FindWindowW", w.HWND, w.LPCWSTR, w.LPCWSTR)
post_message = signature(user, "PostMessageW", w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
create_menu = signature(user, "CreatePopupMenu", w.HMENU)
append_menu = signature(user, "AppendMenuW", w.BOOL, w.HMENU, w.UINT, w.WPARAM, w.LPCWSTR)
cursor_position = signature(user, "GetCursorPos", w.BOOL, c.POINTER(w.POINT))
foreground = signature(user, "SetForegroundWindow", w.BOOL, w.HWND)
track_menu = signature(user, "TrackPopupMenu", w.UINT, w.HMENU, w.UINT, c.c_int, c.c_int,
                       c.c_int, w.HWND, w.LPVOID)
destroy_menu = signature(user, "DestroyMenu", w.BOOL, w.HMENU)
destroy_window = signature(user, "DestroyWindow", w.BOOL, w.HWND)
destroy_icon = signature(user, "DestroyIcon", w.BOOL, w.HANDLE)
unregister = signature(user, "UnregisterClassW", w.BOOL, w.LPCWSTR, w.HINSTANCE)


def open_running_monitor():
    target = find_window(WINDOW_CLASS, None)
    return bool(target and post_message(target, OPEN, 0, 0))


class TrayIcon:
    def __init__(self, root, icon_path, on_open, on_exit):
        self.root = root
        self.on_open = on_open
        self.on_exit = on_exit
        self.events = deque()
        self.closed = False
        self.instance = module_handle(None)
        self.taskbar_created = register_message("TaskbarCreated")
        self.icon = load_image(None, str(icon_path), 1, 0, 0, 0x50)
        if not self.icon:
            raise c.WinError(c.get_last_error())
        self.callback = WNDPROC(self.handle_message)
        window_class = WindowClass(callback=self.callback, module=self.instance, name=WINDOW_CLASS)
        if not register(c.byref(window_class)):
            destroy_icon(self.icon)
            raise c.WinError(c.get_last_error())
        self.window = create_window(0, WINDOW_CLASS, "WhatsApp MCP tray", 0, 0, 0, 0, 0,
                                    None, None, self.instance, None)
        if not self.window:
            unregister(WINDOW_CLASS, self.instance)
            destroy_icon(self.icon)
            raise c.WinError(c.get_last_error())
        self.notification = Notification(size=c.sizeof(Notification), window=self.window, id=ICON_ID,
                                         flags=0x07, message=CALLBACK, icon=self.icon,
                                         tip="WA MCP  ·  AZ Digital")
        self.available = self.add()
        self.root.after(60, self.dispatch_events)
        self.root.after(15000 if self.available else 1000, self.check_icon)

    def add(self):
        return bool(notify_icon(0, c.byref(self.notification)))

    def restore(self):
        # Explorer may lose the icon without broadcasting TaskbarCreated.
        self.available = bool(notify_icon(1, c.byref(self.notification))) or self.add()

    def check_icon(self):
        if not self.closed:
            self.restore()
            self.root.after(15000 if self.available else 1500, self.check_icon)

    def handle_message(self, window, message, wparam, lparam):
        if message == 0x0010:  # WM_CLOSE on the hidden message receiver
            return 0
        if self.taskbar_created and message == self.taskbar_created:
            self.events.append("restore")
            return 0
        if message == OPEN or (message == CALLBACK and lparam in (0x202, 0x203)):
            self.events.append("open")
            return 0
        if message == CALLBACK and lparam == 0x205:
            self.events.append("menu")
            return 0
        return default_window(window, message, wparam, lparam)

    def dispatch_events(self):
        if self.closed:
            return
        while self.events:
            event = self.events.popleft()
            if event == "open":
                self.on_open()
            elif event == "menu":
                self.show_menu()
            else:
                self.restore()
        self.root.after(60, self.dispatch_events)

    def show_menu(self):
        menu = create_menu()
        if not menu:
            return
        try:
            append_menu(menu, 0, 1, "Open WA MCP")
            append_menu(menu, 0x800, 0, None)
            append_menu(menu, 0, 2, "Exit monitor and stop server")
            point = w.POINT()
            cursor_position(c.byref(point))
            foreground(self.window)
            choice = track_menu(menu, 0x182, point.x, point.y, 0, self.window, None)
            post_message(self.window, 0, 0, 0)
        finally:
            destroy_menu(menu)
        if choice == 1:
            self.on_open()
        elif choice == 2:
            self.on_exit()

    def close(self):
        self.closed = True
        notify_icon(2, c.byref(self.notification))
        destroy_window(self.window)
        unregister(WINDOW_CLASS, self.instance)
        destroy_icon(self.icon)
