from importlib.machinery import SourceFileLoader
import importlib.util
from pathlib import Path
import shutil
import sys
import tempfile
from time import monotonic, sleep

from whatsapp_setup import install_payload


work = Path(__file__).resolve().parent
source = SourceFileLoader("whatsapp_monitor", str(work / "whatsapp-monitor.pyw"))
spec = importlib.util.spec_from_loader(source.name, source)
monitor = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = monitor
source.exec_module(monitor)

fixture = Path(tempfile.mkdtemp(prefix="whatsapp-one-file-check-", dir=work))
assets = fixture / "bundled"
assets.mkdir()
shutil.copyfile(work / "whatsapp-mcp-build/whatsapp-mcp.exe", assets / "whatsapp-mcp.exe")
for filename in ("whatsapp-mcp-headers.ps1", "Open-source notices.txt"):
    shutil.copyfile(work / filename, assets / filename)

data_home = fixture / "new-profile"
install_payload(data_home, assets)
token_path = data_home / "token.dpapi"
sealed = token_path.read_bytes()
assert sealed and not any((data_home / "data").iterdir())
install_payload(data_home, assets)
assert token_path.read_bytes() == sealed
assert (data_home / "Open-source notices.txt").is_file()

bridge = monitor.Bridge(data_home=data_home, port=19458)
assert bridge.load_authorization().startswith("Bearer ")
try:
    assert bridge.start().service == "Starting"
    deadline = monotonic() + 15
    while monotonic() < deadline:
        state = bridge.check()
        if state.whatsapp == "Waiting for scan":
            break
        sleep(0.25)
    assert state.whatsapp == "Waiting for scan" and state.mcp == "Verified", state
    assert bridge.relink().qr is not None
    print("Fresh install created its own Windows-protected token, authenticated MCP, and generated a new pairing QR.")
    print("A repeated setup preserved the token and did not import any account or archive.")
finally:
    assert bridge.stop().service == "Stopped"
