# Contributing to WA MCP Monitor

Thanks for helping. WA MCP Monitor is a small project, so every bug report, tested client
configuration and pull request makes a real difference.

## Ways to help

- **Report a bug** with the [bug report form](https://github.com/boodyzina/wa-mcp-monitor/issues/new?template=bug_report.yml).
- **Confirm a client.** Tried WA MCP Monitor with VS Code, Cursor, Windsurf, Claude Desktop through
  `mcp-remote`, or another MCP client? Open a
  [client report](https://github.com/boodyzina/wa-mcp-monitor/issues/new?template=client_report.yml)
  with the configuration that worked, so it can be listed as verified in the README.
- **Suggest a feature** with the [feature request form](https://github.com/boodyzina/wa-mcp-monitor/issues/new?template=feature_request.yml).
- **Improve the docs.** Fixes to the README, FAQ or troubleshooting are always welcome.
- **Share it.** A star, a blog post or a video helps other people find the project.

Questions about the WhatsApp tools themselves (what a tool returns, protocol behaviour) usually
belong upstream in [whatsapp-mcp](https://github.com/StephanMeijer/whatsapp-mcp). This repository is
the Windows app around it.

## Before you open an issue

- Never post your access token, the output of the headers helper, QR codes, phone numbers or message
  content. Redact them from screenshots and logs.
- Include your Windows version, the app version (Windows Settings > Apps > Installed apps) and your MCP client and version.
- Report security problems privately, as described in [SECURITY.md](SECURITY.md).

## Development setup

Requirements: Windows 10 or 11 (x64), Python 3.12, PyInstaller 6.22.3, Go 1.27, Git, and the .NET
Framework 4.8 C# compiler that ships with Windows.

```powershell
git clone https://github.com/boodyzina/wa-mcp-monitor.git
cd wa-mcp-monitor
python -m pip install pyinstaller==6.22.3
./build-fast-monitor.ps1
```

The installer is written to `build/installer`. To try it without touching your own installation,
use a separate Windows user account or a virtual machine.

The checks in `test-*.py` and `verify-fast-install.py` exercise startup, the one-file build and the
window pipe.

## Pull requests

1. Fork the repository and create a branch from `main`.
2. Keep each pull request to one change, and describe what it changes and how you tested it.
3. Match the existing style: plain, short user-facing text, and no new network access. The app must
   keep sending nothing anywhere except WhatsApp traffic.
4. Don't change the pinned server in `server/upstream.json` in the same pull request as other work.
5. CI builds every pull request on Windows; make sure it passes.

By contributing, you agree that your contribution is licensed under the [MPL-2.0](LICENSE).

## Code of conduct

Be respectful and constructive. Harassment, discrimination or personal attacks are not tolerated, and
maintainers may remove comments or block people who break this rule.
