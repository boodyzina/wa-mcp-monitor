$ErrorActionPreference = 'Stop'
Import-Module (Join-Path $PSHOME 'Modules\Microsoft.PowerShell.Security\Microsoft.PowerShell.Security.psd1')
$secureToken = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'token.dpapi') -Raw | ConvertTo-SecureString
$token = [System.Net.NetworkCredential]::new('', $secureToken).Password
@{ Authorization = "Bearer $token" } | ConvertTo-Json -Compress
