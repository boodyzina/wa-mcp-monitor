# Builds whatsapp-mcp.exe from the pinned upstream source (StephanMeijer/whatsapp-mcp, MPL-2.0).
# The pinned source gets the local video export changes and a Windows version resource.
param(
    [string]$Output = (Join-Path (Split-Path -Parent $PSScriptRoot) 'whatsapp-mcp-build\whatsapp-mcp.exe')
)
$ErrorActionPreference = 'Stop'
$upstream = Get-Content -Raw (Join-Path $PSScriptRoot 'upstream.json') | ConvertFrom-Json
$root = Split-Path -Parent $PSScriptRoot
$version = (Get-Content -Raw (Join-Path $root 'VERSION')).Trim()
$source = Join-Path $root 'build\upstream'

if (Test-Path -LiteralPath $source) {
    $resolved = (Resolve-Path -LiteralPath $source).ProviderPath
    if ($resolved -ne $source) { throw "Unexpected upstream checkout path: $resolved" }
    Remove-Item -LiteralPath $resolved -Recurse -Force
}
git -c advice.detachedHead=false -c core.autocrlf=false clone --quiet --depth 1 --branch $upstream.tag $upstream.repository $source
if ($LASTEXITCODE) { throw 'Could not download the upstream source.' }
$head = (git -C $source rev-parse HEAD).Trim()
if ($head -ne $upstream.commit) { throw "Upstream tag $($upstream.tag) now points to $head, not the pinned $($upstream.commit)." }
git -c core.autocrlf=false -C $source apply (Join-Path $PSScriptRoot 'video-export.patch')
if ($LASTEXITCODE) { throw 'Could not apply the video export patch.' }
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'video-export\internal') -Destination $source -Recurse -Force

# Version resource: product name and version of this project, original file name of the server.
$winres = Join-Path $root 'build\tools'
$env:GOBIN = $winres
go install "github.com/tc-hib/go-winres@$($upstream.winresVersion)"
if ($LASTEXITCODE) { throw 'Could not install go-winres.' }
$fileVersion = "$version.0"
Push-Location (Join-Path $source 'cmd\whatsapp-mcp')
try {
    & (Join-Path $winres 'go-winres.exe') simply --arch amd64 --manifest cli `
        --product-name 'WA MCP Monitor' --product-version $fileVersion --file-version $fileVersion `
        --file-description "WhatsApp MCP server $($upstream.tag) with local video export" `
        --original-filename 'whatsapp-mcp.exe' --copyright 'MPL-2.0, see Open-source notices.txt'
    if ($LASTEXITCODE) { throw 'Could not create the version resource.' }
} finally { Pop-Location }

$env:CGO_ENABLED = '0'
$env:GOOS = 'windows'
$env:GOARCH = 'amd64'
$env:GOFLAGS = '-mod=readonly'
New-Item -ItemType Directory -Force (Split-Path -Parent $Output) | Out-Null
Push-Location $source
try {
    # Same flags as upstream's own release build.
    go build -trimpath -buildvcs=false -ldflags "-s -w -X main.version=$($upstream.tag.TrimStart('v'))" -o $Output ./cmd/whatsapp-mcp
    if ($LASTEXITCODE) { throw 'The server build failed.' }
} finally { Pop-Location }
"Built $Output from $($upstream.repository) $($upstream.tag) ($head)"
