"""Exercise the actual WPF release binary with no phone or service access."""
from pathlib import Path
import json
import subprocess
import time

exe=Path(__file__).parent/'whatsapp-monitor-package/check-install/_internal/AZView.exe'
child=subprocess.Popen([exe,'--monitor'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
    stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
packet=dict(service="Starting",wa="Unavailable",mcp="Unavailable",time="12:00:01",
    helper="example --headers",hint="",busy="",events=["12:00:01|Launch test"],show=True)
try:
    child.stdin.write((json.dumps(packet)+"\n").encode())
    child.stdin.flush()
    time.sleep(1.7)
    assert child.poll() is None, child.returncode
    packet.update(service="Stopped",show=False,hint="Local window test")
    child.stdin.write((json.dumps(packet)+"\n").encode())
    child.stdin.flush()
    time.sleep(.45)
    assert child.poll() is None, child.returncode
    child.stdin.close()
    assert child.wait(5)==0,child.returncode
    assert not child.stdout.read()
    print("Release window received status updates and closed cleanly on controller exit.")
finally:
    if child.poll() is None:
        child.terminate()
