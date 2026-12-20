from pathlib import Path
from hashlib import sha256
import json
import os

# WA_STAGE=runtime builds the installed app (dist\runtime). WA_STAGE=installer wraps the
# (by then signed) dist\runtime into the one-file installer. build-fast-monitor.ps1 sets it.
stage = os.environ.get("WA_STAGE", "runtime")
work = Path(SPECPATH)
parts = work / "build" / "parts"
version = str(work / "build" / "version_info.txt")
icon = str(work / "whatsapp-monitor.ico")
a = Analysis([str(work / "whatsapp-monitor.pyw")], datas=[(icon, "."), (str(parts / "AZView.exe"), ".")])
pyz = PYZ(a.pure)

if stage == "runtime":
    # The task runs the installed executable directly.
    runtime = EXE(pyz, a.scripts, exclude_binaries=True, name="monitor-runtime",
                  icon=icon, console=False, upx=False, version=version)
    COLLECT(runtime, a.binaries, a.datas, name="runtime", upx=False)

elif stage == "installer":
    # The installer carries exactly the files of dist\runtime, so their hashes match the
    # manifest even though this is a second PyInstaller run.
    runtime_dir = Path(DISTPATH) / "runtime"
    folder = runtime_dir / "_internal"
    files = {p.relative_to(folder).as_posix(): sha256(p.read_bytes()).hexdigest()
             for p in folder.rglob("*") if p.is_file()}
    manifest = Path(workpath) / "runtime-files.json"
    manifest.write_text(json.dumps(files, sort_keys=True), encoding="utf-8")
    # DATA, so PyInstaller stores the files byte for byte (signatures and hashes intact).
    bundled = [(name, str(folder / name), "DATA") for name in files]
    payload = [
        ("monitor-runtime.exe", str(runtime_dir / "monitor-runtime.exe"), "DATA"),
        ("runtime-files.json", str(manifest), "DATA"),
        ("whatsapp-mcp.exe", str(parts / "whatsapp-mcp.exe"), "DATA"),
        ("whatsapp-mcp-headers.ps1", str(parts / "whatsapp-mcp-headers.ps1"), "DATA"),
        ("Open-source notices.txt", str(work / "Open-source notices.txt"), "DATA"),
    ]
    EXE(pyz, a.scripts, bundled, payload, name="WhatsApp MCP Monitor",
        icon=icon, console=False, upx=False, version=version)

else:
    raise SystemExit(f"Unknown WA_STAGE {stage!r}")
