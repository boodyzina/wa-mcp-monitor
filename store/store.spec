from pathlib import Path

root = Path(SPECPATH)
icon = str(root / "whatsapp-monitor.ico")
app = Analysis([str(root / "whatsapp-monitor.pyw")], datas=[(icon, "."), (str(root / "AZView.exe"), ".")])
helper = Analysis([str(root / "headers.py")])
def program(analysis, name, console):
    return EXE(PYZ(analysis.pure), analysis.scripts, exclude_binaries=True,
               name=name, icon=icon, console=console, upx=False)
main = program(app, "AZMonitor", False)
auth = program(helper, "AZMcpHeaders", True)
COLLECT(main, auth, app.binaries, app.datas, helper.binaries, helper.datas,
        name="App", upx=False)
