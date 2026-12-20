"""Produce a local validation build, or use a Partner Center assigned identity."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from xml.sax.saxutils import quoteattr

ROOT = Path(__file__).resolve().parent
WORK = ROOT.parent
sys.path.insert(1, str(WORK))  # build_info.py, written by build-fast-monitor.ps1
from whatsapp_setup import APP_NAME, SERVER_HASH, checksum


def find_makeappx():
    """Use the Windows SDK installed on this machine (store/sdk is only a local fallback)."""
    local = ROOT / "sdk" / "makeappx.exe"
    if local.is_file():
        return local
    kits = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Windows Kits/10/bin"
    found = sorted(kits.glob("10.*/x64/makeappx.exe"), key=lambda p: tuple(int(n) for n in p.parts[-3].split(".")))
    if not found:
        raise FileNotFoundError("makeappx.exe not found. Install the Windows SDK.")
    return found[-1]


SDK = find_makeappx()
PUBLISHER = "CN=36BA6154-3AAC-4401-A6FE-318A3EEFD582"
TOOLING = WORK / "whatsapp-monitor-package/tooling"


def prepare(src):
    for name in ("store.spec", "headers.py", "whatsapp_setup.py"):
        shutil.copyfile(ROOT / name, src / name)
    shutil.copyfile(WORK / "build_info.py", src / "build_info.py")
    shutil.copyfile(WORK / "whatsapp-monitor.ico", src / "whatsapp-monitor.ico")
    for name in ("monitor_controller.py", "whatsapp_tray.py"):
        shutil.copyfile(WORK / name, src / name)
    subprocess.run(["pwsh.exe", "-NoProfile", "-File", str(WORK / "ui/build-ui.ps1")],check=True)
    shutil.copyfile(WORK / "ui/AZView.exe",src / "AZView.exe")
    code = (WORK / "whatsapp-monitor.pyw").read_text(encoding="utf-8")
    edits = [
        ('from whatsapp_setup import DATA_HOME', 'from whatsapp_setup import BIN, TRAY_LAUNCH, DATA_HOME'),
        ('startup = sys.argv[1:] == ["--startup"]',
         'startup = Path(sys.executable) == TRAY_LAUNCH or sys.argv[1:] == ["--startup"]'),
        ('if checksum(self.data_home / "whatsapp-mcp.exe")', 'if checksum(BIN / "whatsapp-mcp.exe")'),
        ('[self.data_home / "whatsapp-mcp.exe"]', '[BIN / "whatsapp-mcp.exe"]'),
        ('        owned = self.process is not None and self.process.poll() is None\n        try:',
         '''        owned = self.process is not None and self.process.poll() is None
        if not owned:
            self.session = None
            if self.process is not None:
                self.process = None
                return Snapshot(hint="The server exited.", retryable=True)
            return Snapshot()
        try:'''),
        ('        except OSError:\n            state = self.check()\n            if state.service != "Stopped":\n                return state',
         '''        except OSError:
            return Snapshot(service="Check failed", retryable=True,
                            hint="Port 18457 is busy. Exit any other running copy of WhatsApp MCP.")'''),
    ]
    for old, new in edits:
        if code.count(old) != 1:
            raise ValueError("Source changed. Review " + old)
        code = code.replace(old, new)
    (src / "whatsapp-monitor.pyw").write_text(code, encoding="utf-8")


def make_manifest(identity, version):
    return f'''<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
 xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
 xmlns:desktop="http://schemas.microsoft.com/appx/manifest/desktop/windows10"
 xmlns:uap3="http://schemas.microsoft.com/appx/manifest/uap/windows10/3"
 xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
 IgnorableNamespaces="uap desktop uap3 rescap">
 <Identity Name={quoteattr(identity)} Publisher={quoteattr(PUBLISHER)} Version={quoteattr(version)} ProcessorArchitecture="x64"/>
 <Properties>
  <DisplayName>{APP_NAME}</DisplayName><PublisherDisplayName>AZ Digital</PublisherDisplayName>
  <Logo>Assets\\StoreLogo.png</Logo>
 </Properties>
 <Dependencies><TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.19041.0" MaxVersionTested="10.0.26100.0"/></Dependencies>
 <Resources><Resource Language="en-us"/></Resources>
 <Applications>
  <Application Id="Monitor" Executable="App\\AZMonitor.exe" EntryPoint="Windows.FullTrustApplication">
   <uap:VisualElements DisplayName="{APP_NAME}" Description="Independent local MCP connection monitor for WhatsApp"
    BackgroundColor="transparent" Square150x150Logo="Assets\\Square150.png" Square44x44Logo="Assets\\Square44.png"/>
   <Extensions>
    <desktop:Extension Category="windows.startupTask" Executable="App\\AZStartup.exe" EntryPoint="Windows.FullTrustApplication">
     <desktop:StartupTask TaskId="AZMonitorStartup" Enabled="true" DisplayName="{APP_NAME}"/>
    </desktop:Extension>
    <uap3:Extension Category="windows.appExecutionAlias" Executable="App\\AZMcpHeaders.exe" EntryPoint="Windows.FullTrustApplication">
     <uap3:AppExecutionAlias><desktop:ExecutionAlias Alias="az-mcp-headers.exe"/></uap3:AppExecutionAlias>
    </uap3:Extension>
   </Extensions>
  </Application>
 </Applications>
 <Capabilities><rescap:Capability Name="runFullTrust"/></Capabilities>
</Package>'''


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--identity", default="AZDigital.WAMCP", choices=["AZDigital.WAMCP"])
    args.add_argument("--version", default="1.0.0.0")
    args.add_argument("--repack", action="store_true")
    opt = args.parse_args()
    identity = opt.identity
    server = WORK / "whatsapp-mcp-build/whatsapp-mcp.exe"
    if checksum(server) != SERVER_HASH:
        raise ValueError("Unexpected upstream binary")
    src = ROOT / "src"
    src.mkdir(exist_ok=True)
    prepare(src)
    if not opt.repack:
        subprocess.run([sys.executable, "-c",
                        "import sys;sys.path.insert(0,sys.argv[1]);from PyInstaller.__main__ import run;run(sys.argv[2:])",
                        str(TOOLING), "--noconfirm", "--log-level", "WARN", "store.spec"], cwd=src, check=True)
    dest = ROOT / "validation"
    dest.mkdir(parents=True, exist_ok=True)
    file = dest / f"WA-MCP_{opt.version}_x64-DRAFT.msix"
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        staging = Path(temp)
        folder = staging / "App"
        shutil.copytree(src / "dist/App", folder)
        shutil.copyfile(folder / "AZMonitor.exe", folder / "AZStartup.exe")
        shutil.copyfile(server, folder / server.name)
        shutil.copyfile(WORK / "Open-source notices.txt", folder / "Open-source notices.txt")
        shutil.copytree(ROOT / "Assets", staging / "Assets")
        manifest = make_manifest(identity, opt.version)
        ET.fromstring(manifest)
        (staging / "AppxManifest.xml").write_text(manifest, encoding="utf-8")
        subprocess.run([SDK, "pack", "/o", "/d", staging, "/p", file], check=True)
        with zipfile.ZipFile(file) as msix:
            expected = {p.relative_to(staging).as_posix():p for p in staging.rglob("*") if p.is_file()}
            seen = set()
            from urllib.parse import unquote
            for name in msix.namelist():
                key = unquote(name).replace("\\", "/")
                if key in {"AppxBlockMap.xml", "[Content_Types].xml"}:
                    continue
                if key not in expected or key.lower().endswith((".db", ".dpapi", ".ps1", ".log", ".pfx", ".wal")):
                    raise ValueError("Unexpected file " + key)
                if sha256(msix.read(name)).hexdigest() != checksum(expected[key]):
                    raise ValueError("Payload mismatch " + key)
                seen.add(key)
            assert set(expected) == seen
            print(f"Checked all {len(seen)} files. Server and runtime match. SHA256 {checksum(file)}")
    print(file)


if __name__ == "__main__":
    main()
