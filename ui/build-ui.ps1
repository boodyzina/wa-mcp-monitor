param([switch]$Preview)
$ErrorActionPreference='Stop'
$framework="$env:windir\Microsoft.NET\Framework64\v4.0.30319"
$root=Split-Path -Parent $PSScriptRoot
$version=(Get-Content -Raw (Join-Path $root 'VERSION')).Trim()
# Product name and version in the file's version resource (required for signing).
$info=Join-Path $root 'build\AssemblyInfo.cs'
New-Item -ItemType Directory -Force (Split-Path -Parent $info) | Out-Null
@"
using System.Reflection;
[assembly: AssemblyTitle("WhatsApp MCP Monitor window")]
[assembly: AssemblyProduct("WA MCP Monitor")]
[assembly: AssemblyCompany("AZ Digital")]
[assembly: AssemblyCopyright("MPL-2.0")]
[assembly: AssemblyVersion("$version.0")]
[assembly: AssemblyFileVersion("$version.0")]
[assembly: AssemblyInformationalVersion("$version")]
"@ | Set-Content -Encoding utf8 $info
Push-Location $PSScriptRoot
try {
    $buildArgs=@('/nologo','/optimize+','/platform:x64','/codepage:65001',"/lib:$framework\WPF",'/reference:PresentationCore.dll,PresentationFramework.dll,WindowsBase.dll,System.Xaml.dll,System.Web.Extensions.dll','/win32icon:..\whatsapp-monitor.ico','/resource:Window.xaml,Window.xaml','/resource:..\whatsapp-monitor.ico,brand.ico')
    if($Preview){$buildArgs+=@('/target:exe','/define:PREVIEW','/out:Preview.exe','Preview.cs')}
    else{$buildArgs+=@('/target:winexe','/out:AZView.exe')}
    & "$framework\csc.exe" @buildArgs Main.cs Signal.cs $info
    if ($LASTEXITCODE) {throw 'Failed to compile the native interface.'}
    if ($Preview) {
        & .\Preview.exe
        if ($LASTEXITCODE){throw 'Visual preview failed.'}
    }
} finally {Pop-Location}
