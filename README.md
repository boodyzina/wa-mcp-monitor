# WA MCP Monitor

A small Windows tray app that runs a local [MCP](https://modelcontextprotocol.io) server for your
WhatsApp account, so AI agents on your own PC (for example Claude) can read, search and send your
messages. The monitor starts the server, shows its status, walks you through linking your phone with a
QR code, and gives agents the local connection details.

> **Not affiliated with WhatsApp or Meta.** "WhatsApp" is a trademark of WhatsApp LLC. This project
> bundles [whatsapp-mcp](https://github.com/StephanMeijer/whatsapp-mcp), which talks to WhatsApp
> through [whatsmeow](https://github.com/tulir/whatsmeow), an unofficial implementation of the
> WhatsApp Web protocol. WhatsApp's Terms of Service do not allow unofficial clients or automated
> messaging, and WhatsApp can suspend accounts that use them. Use it at your own risk.

## What it does

- Links to your WhatsApp account as a linked device (like WhatsApp Web), using a QR code.
- Serves MCP on `http://127.0.0.1:18457/mcp`, reachable from this PC only, protected by a random
  token that is created on first run and stored encrypted for your Windows account (DPAPI).
- Asks on first install whether to start at Windows sign-in. You can change this later in Settings.
- Installs for your Windows account only, to `%LOCALAPPDATA%\WhatsAppMCP`, without administrator rights.
- Sends nothing anywhere except to WhatsApp itself. See the [privacy policy](PRIVACY.md).

## Download

Get `WhatsApp-MCP-Monitor.exe` from the [latest release](https://github.com/boodyzina/wa-mcp-monitor/releases/latest).
Each release lists SHA-256 checksums in `SHA256SUMS.txt`, and every file is built by
[GitHub Actions](.github/workflows/build.yml) from the tagged source.

To uninstall, use **Settings > Uninstall** in the app, or Windows **Settings > Apps > Installed apps >
WhatsApp MCP Monitor**. Uninstalling stops the server, removes the sign-in entry and deletes
`%LOCALAPPDATA%\WhatsAppMCP`, including the WhatsApp link and saved messages. Afterwards, log out the
PC under **Linked devices** in WhatsApp on your phone.

## Build from source

Requirements: Windows 10 or 11 (x64), Python 3.12, PyInstaller 6.22.3, Go 1.27, Git, and the .NET
Framework 4.8 C# compiler that ships with Windows.

```powershell
python -m pip install pyinstaller==6.22.3
./build-fast-monitor.ps1
```

The installer lands in `build/installer`. The build:

1. Builds `whatsapp-mcp.exe` from the upstream source pinned in [server/upstream.json](server/upstream.json),
   unmodified ([server/build-server.ps1](server/build-server.ps1)).
2. Builds the window (`ui/`) and the Python monitor, which pins the SHA-256 of the server it ships with.
3. Wraps everything into a one-file installer.

The Microsoft Store (MSIX) edition is built with `python store/build.py` and needs the Windows SDK.

## Code signing policy

Free code signing provided by [SignPath.io](https://about.signpath.io), certificate by
[SignPath Foundation](https://signpath.org).

*Status: application pending. Until it is approved, releases are unsigned.*

- Only files built by this repository's [GitHub Actions workflow](.github/workflows/build.yml) from a
  release tag are signed: `whatsapp-mcp.exe` (built here from the pinned upstream source), the
  window `AZView.exe`, the headers helper `whatsapp-mcp-headers.ps1`, the installed app and the installer.
- The Python runtime libraries inside the app are already signed by the Python Software Foundation and
  Microsoft; the build fails if any bundled library is not validly signed.
- Every release is approved manually before it is signed.

Team roles:

- Committers and reviewers: [boodyzina](https://github.com/boodyzina)
- Approvers: [boodyzina](https://github.com/boodyzina)

All team members use multi-factor authentication on GitHub and SignPath. Changes from people outside the
team are reviewed by a team member before they are merged.

Privacy: this program will not transfer any information to other networked systems unless specifically
requested by the user or the person installing or operating it. The only networked system it connects to
is WhatsApp, for the account you link. Details are in the [privacy policy](PRIVACY.md).

## Licence

[MPL-2.0](LICENSE). The bundled server and other third-party components keep their own licences, listed
in [Open-source notices.txt](Open-source%20notices.txt).
