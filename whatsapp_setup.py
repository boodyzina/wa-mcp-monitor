import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import winreg

# Written by build-fast-monitor.ps1 from the server binary this build bundles (after it is signed).
from build_info import SERVER_HASH, VERSION


APP_NAME = "WhatsApp MCP Monitor"
TASK_NAME = APP_NAME + " at sign-in"
DATA_HOME = Path(os.environ["LOCALAPPDATA"]) / "WhatsAppMCP"
ASSETS = Path(__file__).resolve().parent
STATE = "installed-v1"
LEGACY_TOKEN = Path(os.environ["USERPROFILE"]) / "Documents/Codex/tools/whatsapp-mcp/token.dpapi"
POWERSHELL = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\WhatsAppMCPMonitor"


def notice_path():
    return DATA_HOME / "Open-source notices.txt"


def client_command():
    helper = DATA_HOME / "whatsapp-mcp-headers.ps1"
    return f'powershell.exe -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "{helper}"'


def literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def powershell(script, timeout=30):
    prelude = "$ErrorActionPreference='Stop'\n$env:PSModulePath=(Join-Path $PSHOME 'Modules')+';'+$env:PSModulePath\n"
    command = base64.b64encode((prelude + script).encode("utf-16-le")).decode("ascii")
    return subprocess.run([POWERSHELL, "-NoLogo", "-NoProfile", "-NonInteractive", "-EncodedCommand", command],
                          capture_output=True, check=True, timeout=timeout, creationflags=subprocess.CREATE_NO_WINDOW)


def checksum(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def copy_resource(source, target, expected=None):
    fingerprint = expected or checksum(source)
    if target.is_file() and checksum(target) == fingerprint:
        return
    if expected and checksum(source) != expected:
        raise ValueError("The bundled server failed its integrity check.")
    staging = target.with_suffix(target.suffix + ".new")
    try:
        shutil.copyfile(source, staging)
        staging.replace(target)
    finally:
        staging.unlink(missing_ok=True)


def initialize_home(directory):
    directory.mkdir(exist_ok=True)
    if directory.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise OSError("The local app-data folder points to another location.")
    state = directory / STATE
    if state.exists():
        return
    powershell(f"""
Import-Module (Join-Path $PSHOME 'Modules\\Microsoft.PowerShell.Security\\Microsoft.PowerShell.Security.psd1')
$directory = {literal(directory)}
$acl = [System.Security.AccessControl.DirectorySecurity]::new()
$acl.SetAccessRuleProtection($true, $false)
$owner = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
foreach ($id in @($owner, 'S-1-5-18', 'S-1-5-32-544')) {{
    $sid = [System.Security.Principal.SecurityIdentifier]::new($id)
    $acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new(
        $sid, 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow'))
}}
[System.IO.Directory]::SetAccessControl($directory, $acl)
""")
    state.touch()


def ensure_token(directory):
    token = directory / "token.dpapi"
    if token.exists():
        return
    if directory == DATA_HOME and LEGACY_TOKEN.is_file():
        shutil.copyfile(LEGACY_TOKEN, token)
        return
    powershell(f"""
Import-Module (Join-Path $PSHOME 'Modules\\Microsoft.PowerShell.Security\\Microsoft.PowerShell.Security.psd1')
$file = {literal(token)}
$bytes = [byte[]]::new(32)
$random = [System.Security.Cryptography.RandomNumberGenerator]::Create()
try {{ $random.GetBytes($bytes) }} finally {{ $random.Dispose() }}
$value = [BitConverter]::ToString($bytes).Replace('-', '')
$sealed = ConvertTo-SecureString -String $value -AsPlainText -Force | ConvertFrom-SecureString
[IO.File]::WriteAllText($file, $sealed)
""")


def configure_startup(installed):
    powershell(f"""
$exe = {literal(installed)}
$appName = {literal(APP_NAME)}
$taskName = {literal(TASK_NAME)}
$folder = Split-Path -Parent $exe
$startup = [Environment]::GetFolderPath([Environment+SpecialFolder]::Startup)
$linkPath = Join-Path $startup ($appName + '.lnk')
$parkedLink = Join-Path $folder 'Startup disabled.lnk'
$shell = New-Object -ComObject WScript.Shell
$task = $null
try {{
    Import-Module (Join-Path $PSHOME 'Modules\\ScheduledTasks\\ScheduledTasks.psd1')
    $task = Get-ScheduledTask -TaskName $taskName -TaskPath '\\' -ErrorAction SilentlyContinue
}} catch {{}}

if ($task -and $task.Actions.Count -eq 1 -and $task.Actions[0].Execute.Trim('"') -eq $exe) {{
    if ($task.Triggers.Count -eq 1 -and $task.Triggers[0].CimClass.CimClassName -eq 'MSFT_TaskLogonTrigger' -and $task.Triggers[0].Delay -eq 'PT10S') {{
        $trigger = New-ScheduledTaskTrigger -AtLogOn -User $task.Triggers[0].UserId
        Set-ScheduledTask -TaskName $taskName -TaskPath '\\' -Trigger $trigger | Out-Null
    }}
    if ($task.Actions[0].Arguments -ne '--startup') {{
        $action = New-ScheduledTaskAction -Execute $exe -Argument '--startup' -WorkingDirectory $folder
        Set-ScheduledTask -TaskName $taskName -TaskPath '\\' -Action $action | Out-Null
    }}
    exit 0
}}

if (-not $task -and (Test-Path -LiteralPath $parkedLink)) {{ exit 0 }}

if (-not $task -and -not (Test-Path -LiteralPath $linkPath)) {{
    try {{
        $account = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
        $action = New-ScheduledTaskAction -Execute $exe -Argument '--startup' -WorkingDirectory $folder
        $trigger = New-ScheduledTaskTrigger -AtLogOn -User $account
        $principal = New-ScheduledTaskPrincipal -UserId $account -LogonType Interactive -RunLevel Limited
        $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
            -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero) `
            -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
        Register-ScheduledTask -TaskName $taskName -TaskPath '\\' -Action $action -Trigger $trigger `
            -Principal $principal -Settings $settings -Description 'Start WhatsApp MCP in the notification area at sign-in.' | Out-Null
        exit 0
    }} catch {{}}
}}

if (Test-Path -LiteralPath $linkPath) {{
    $old = $shell.CreateShortcut($linkPath)
    if ($old.TargetPath -ne $exe) {{ throw 'An unrelated app already uses this Startup shortcut name.' }}
    if ($old.Arguments -eq '--startup') {{ exit 0 }}
}}
$link = $shell.CreateShortcut($linkPath)
$link.TargetPath = $exe
$link.Arguments = '--startup'
$link.WorkingDirectory = $folder
$link.Description = 'Start WhatsApp MCP in the notification area at sign-in.'
$link.Save()
""")


def startup_status(change=None):
    if not getattr(sys, "frozen", False):
        return "unavailable"
    installed = DATA_HOME / f"{APP_NAME}.exe"
    if change == "enable":
        configure_startup(installed)
    result = powershell(f"""
$exe = {literal(installed)}
$name = {literal(TASK_NAME)}
$change = {literal(change or 'check')}
$link = Join-Path ([Environment]::GetFolderPath('Startup')) {literal(APP_NAME + '.lnk')}
$parked = Join-Path (Split-Path -Parent $exe) 'Startup disabled.lnk'
$shell = New-Object -ComObject WScript.Shell
$task = Get-ScheduledTask -TaskPath '\\' -TaskName $name -ErrorAction SilentlyContinue
if ($task -and ($task.Actions.Count -ne 1 -or $task.Actions[0].Execute.Trim('"') -ne $exe)) {{
    throw 'The task belongs to another application.'
}}
foreach ($path in @($link,$parked)) {{
    if ((Test-Path -LiteralPath $path) -and ($shell.CreateShortcut($path).TargetPath -ne $exe)) {{
        throw 'The shortcut belongs to another application.'
    }}
}}
if ($change -eq 'disable') {{
    if ($task) {{ Disable-ScheduledTask -InputObject $task | Out-Null }}
    if (Test-Path -LiteralPath $link) {{ Move-Item -LiteralPath $link -Destination $parked }}
}} elseif ($change -eq 'enable') {{
    if ($task) {{ Enable-ScheduledTask -InputObject $task | Out-Null }}
    elseif (Test-Path -LiteralPath $parked) {{ Move-Item -LiteralPath $parked -Destination $link }}
}}
if ($task) {{ $task = Get-ScheduledTask -TaskPath '\\' -TaskName $name }}
if ($task -and $task.Settings.Enabled) {{ 'on' }}
elseif (Test-Path -LiteralPath $link) {{ 'windows' }}
else {{ 'off' }}
""")
    return result.stdout.decode("ascii").strip()


def install_payload(directory, bundle):
    initialize_home(directory)
    copy_resource(bundle / "whatsapp-mcp.exe", directory / "whatsapp-mcp.exe", SERVER_HASH)
    copy_resource(bundle / "whatsapp-mcp-headers.ps1", directory / "whatsapp-mcp-headers.ps1")
    copy_resource(bundle / "Open-source notices.txt", directory / "Open-source notices.txt")
    ensure_token(directory)
    (directory / "data").mkdir(exist_ok=True)


def install_runtime(directory, bundle):
    files = json.loads((bundle / "runtime-files.json").read_text(encoding="utf-8"))
    internal = directory / "_internal"
    for name, digest in files.items():
        target = internal / name
        if not target.resolve().is_relative_to(directory.resolve() / "_internal"):
            raise ValueError("Invalid runtime file location.")
        target.parent.mkdir(parents=True, exist_ok=True)
        copy_resource(bundle / name, target, digest)
    installed = directory / f"{APP_NAME}.exe"
    copy_resource(bundle / "monitor-runtime.exe", installed)
    return installed


def installed_runtime():
    return getattr(sys, "frozen", False) and ASSETS == DATA_HOME / "_internal"


def register_uninstall(installed):
    """List the app in Windows Settings > Apps > Installed apps, for this user only."""
    size = sum(f.stat().st_size for f in installed.parent.rglob("*") if f.is_file()) // 1024
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY, 0, winreg.KEY_SET_VALUE) as key:
        for name, value in (("DisplayName", APP_NAME), ("DisplayVersion", VERSION), ("Publisher", "AZ Digital"),
                            ("DisplayIcon", str(installed)), ("InstallLocation", str(installed.parent)),
                            ("UninstallString", f'"{installed}" --uninstall'),
                            ("URLInfoAbout", "https://github.com/boodyzina/wa-mcp-monitor")):
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
        for name, value in (("NoModify", 1), ("NoRepair", 1), ("EstimatedSize", size)):
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, value)


def install(ask_startup=None):
    """Copy the app to the local app-data folder. ask_startup() decides sign-in startup on a first install."""
    if not getattr(sys, "frozen", False):
        return None
    if installed_runtime():
        return None
    first = not (DATA_HOME / f"{APP_NAME}.exe").exists()
    install_payload(DATA_HOME, ASSETS)
    installed = install_runtime(DATA_HOME, ASSETS)
    register_uninstall(installed)
    try:
        if first:
            # Never add a sign-in entry without asking. It can be changed later in Settings.
            if ask_startup is not None and ask_startup():
                configure_startup(installed)
        elif startup_status() in ("on", "windows"):
            # An update keeps the user's earlier choice and only repairs the existing entry.
            configure_startup(installed)
    except (OSError, subprocess.SubprocessError):
        return "Windows sign-in setup could not be registered. Open the monitor to run the server."
    return None


def can_uninstall():
    return getattr(sys, "frozen", False) and (DATA_HOME / f"{APP_NAME}.exe").is_file()


def uninstall():
    """Start a cleanup process that waits for this one to exit, then removes everything the app added.

    It stops the monitor and server, removes the sign-in task or shortcut and the Installed apps entry,
    and deletes the local app-data folder with the WhatsApp link and saved messages.
    """
    registry = "HKCU:\\" + UNINSTALL_KEY
    script = rf"""
$ErrorActionPreference = 'Continue'
$parent = {os.getpid()}
$folder = {literal(DATA_HOME)}
$appName = {literal(APP_NAME)}
$taskName = {literal(TASK_NAME)}
$exe = Join-Path $folder ($appName + '.exe')
try {{ Wait-Process -Id $parent -Timeout 60 -ErrorAction Stop }} catch {{}}
$prefix = $folder.TrimEnd('\') + '\'
Get-Process | Where-Object {{ $_.Path -and $_.Path.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase) }} |
    ForEach-Object {{ Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue; $_.WaitForExit(5000) | Out-Null }}
try {{
    Import-Module (Join-Path $PSHOME 'Modules\ScheduledTasks\ScheduledTasks.psd1')
    $task = Get-ScheduledTask -TaskName $taskName -TaskPath '\' -ErrorAction SilentlyContinue
    if ($task -and $task.Actions.Count -eq 1 -and $task.Actions[0].Execute.Trim('"') -eq $exe) {{
        Unregister-ScheduledTask -TaskName $taskName -TaskPath '\' -Confirm:$false
    }}
}} catch {{}}
$shell = New-Object -ComObject WScript.Shell
$link = Join-Path ([Environment]::GetFolderPath('Startup')) ($appName + '.lnk')
if ((Test-Path -LiteralPath $link) -and $shell.CreateShortcut($link).TargetPath -eq $exe) {{
    Remove-Item -LiteralPath $link -Force
}}
Remove-Item -LiteralPath {literal(registry)} -Recurse -Force -ErrorAction SilentlyContinue
$item = Get-Item -LiteralPath $folder -Force -ErrorAction SilentlyContinue
if ($item -and -not ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {{
    for ($i = 0; $i -lt 15 -and (Test-Path -LiteralPath $folder); $i++) {{
        # Directory.Delete removes links inside the folder without following them.
        try {{ [IO.Directory]::Delete($folder, $true) }} catch {{ Start-Sleep -Seconds 1 }}
    }}
}}
if (Test-Path -LiteralPath $folder) {{
    $shell.Popup("Some files could not be removed. Delete this folder yourself:`n$folder", 0, $appName, 48) | Out-Null
}} else {{
    $shell.Popup("$appName was removed from this PC.", 0, $appName, 64) | Out-Null
}}
"""
    command = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    arguments = [POWERSHELL, "-NoLogo", "-NoProfile", "-NonInteractive", "-EncodedCommand", command]
    detached = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    try:
        # Outlive this process even when Task Scheduler started it inside a job.
        subprocess.Popen(arguments, creationflags=detached | subprocess.CREATE_BREAKAWAY_FROM_JOB, close_fds=True)
    except OSError:
        subprocess.Popen(arguments, creationflags=detached, close_fds=True)
