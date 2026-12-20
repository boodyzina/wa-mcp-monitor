"""MSIX edition. All executable files stay in the Windows-managed package."""
import ctypes as c
from ctypes import wintypes as w
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys

# Written by build-fast-monitor.ps1 from the server binary this build bundles.
from build_info import SERVER_HASH

APP_NAME = "WA MCP"
BIN = Path(sys.executable).parent
TRAY_LAUNCH = BIN / "AZStartup.exe"


def notice_path():
    return BIN / "Open-source notices.txt"


def client_command():
    helper = Path(os.environ["LOCALAPPDATA"]) / "Microsoft/WindowsApps/az-mcp-headers.exe"
    return f'"{helper}" --headers'


def startup_status(change=None):
    # Windows owns the user's packaged StartupTask choice.
    return "windows"


def app_home():
    size = w.UINT(256)
    family = c.create_unicode_buffer(size.value)
    get_family = c.WinDLL("kernel32").GetCurrentPackageFamilyName
    get_family.argtypes = (c.POINTER(w.UINT), w.LPWSTR)
    result = get_family(c.byref(size), family)
    if result or not family.value:
        if getattr(sys, "frozen", False):
            raise OSError("Start this edition from its installed Windows package.")
        return Path(__file__).parent / "isolated-test"
    return Path(os.environ["LOCALAPPDATA"]) / "Packages" / family.value / "LocalState"


DATA_HOME = app_home()


def checksum(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def installed_runtime():
    return getattr(sys, "frozen", False)


class Blob(c.Structure):
    _fields_ = [("size", w.DWORD), ("ptr", c.c_void_p)]


def protect(data, *, decrypt=False):
    crypt = c.WinDLL("crypt32", use_last_error=True)
    call = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    call.argtypes = [c.POINTER(Blob)] + [c.c_void_p] * 4 + [w.DWORD, c.POINTER(Blob)]
    call.restype = w.BOOL
    free = c.WinDLL("kernel32").LocalFree
    free.argtypes = [c.c_void_p]
    free.restype = c.c_void_p
    buffer = c.create_string_buffer(data)
    source = Blob(len(data), c.addressof(buffer))
    target = Blob()
    try:
        if not call(c.byref(source), None, None, None, None, 1, c.byref(target)):
            raise c.WinError(c.get_last_error())
        return c.string_at(target.ptr, target.size)
    finally:
        c.memset(source.ptr, 0, source.size)
        if target.ptr:
            c.memset(target.ptr, 0, target.size)
            free(target.ptr)


def install(ask_startup=None):
    # Windows manages the packaged app's startup task and uninstall.
    (DATA_HOME / "data").mkdir(parents=True, exist_ok=True)
    token = DATA_HOME / "token.dpapi"
    if not token.exists():
        sealed = protect(secrets.token_hex(32).encode("utf-16-le"))
        staging = token.with_suffix(".new")
        staging.write_text(sealed.hex(), encoding="ascii")
        staging.replace(token)


def header_json():
    sealed = bytes.fromhex((DATA_HOME / "token.dpapi").read_text(encoding="ascii"))
    token = protect(sealed, decrypt=True).decode("utf-16-le")
    if len(token) != 64 or any(ch not in '0123456789abcdef' for ch in token):
        raise ValueError("Invalid protected credential")
    return json.dumps({"Authorization": "Bearer " + token})
