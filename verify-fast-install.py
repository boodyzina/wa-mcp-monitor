import hashlib
import json
import sys
from pathlib import Path
from whatsapp_setup import install_runtime, checksum, SERVER_HASH

work = Path(__file__).resolve().parent
package = work / "whatsapp-monitor-package"
sys.path.insert(0, str(package / "tooling"))
from PyInstaller.archive.readers import CArchiveReader

archive = CArchiveReader(str(package / "dist/WhatsApp MCP Monitor.exe"))
bundle = package / "check-bundle"
bundle.mkdir(exist_ok=True)
manifest = archive.extract("runtime-files.json")
files = json.loads(manifest)
assert hashlib.sha256(archive.extract("whatsapp-mcp.exe")).hexdigest() == SERVER_HASH
assert not any(name.endswith((".dpapi", ".db", ".log")) for name in archive.toc)
for name in [*files, "monitor-runtime.exe", "runtime-files.json"]:
    target = bundle / name
    assert target.resolve().is_relative_to(bundle)
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_bytes(archive.extract(str(Path(name))))
stage = package / "check-install"
app = install_runtime(stage, bundle)
assert checksum(app) == checksum(package / "dist/runtime/monitor-runtime.exe")
assert all(checksum(stage / "_internal" / key) == digest for key, digest in files.items())
print(f"Standalone package verified. {len(files)} installed runtime files matched. No token or database bundled.")
