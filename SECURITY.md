# Security policy

WA MCP Monitor gives AI agents access to a personal WhatsApp account, so security reports are taken
seriously.

## Supported versions

Only the [latest release](https://github.com/boodyzina/wa-mcp-monitor/releases/latest) receives
security fixes. Please update before reporting.

## Reporting a vulnerability

**Please do not open a public issue.** Report privately through
[GitHub private vulnerability reporting](https://github.com/boodyzina/wa-mcp-monitor/security/advisories/new).

Include:

- what an attacker can do, and what they need first (local access, another Windows user, a malicious
  web page, and so on);
- steps to reproduce, and the app and Windows versions;
- no real tokens, phone numbers or messages.

You should get a first reply within 7 days. Once a fix is released, the advisory is published and you
are credited if you wish.

Vulnerabilities in the WhatsApp server itself belong upstream in
[whatsapp-mcp](https://github.com/StephanMeijer/whatsapp-mcp/security) or
[whatsmeow](https://github.com/tulir/whatsmeow). If you're not sure, report here and it will be
forwarded.

## Security model

In scope:

- The MCP endpoint listens on `127.0.0.1:18457` only.
- Every request needs a random bearer token, stored encrypted with Windows DPAPI for the installing
  user, so other Windows users on the same PC can't use it.
- The monitor checks the server's SHA-256 before starting it.
- The app makes no network connections of its own; only the server connects, and only to WhatsApp.

Out of scope:

- Anything running as the same Windows user. Such a program can run the headers helper or read the
  archive, just like it can read your browser data.
- What a connected AI agent does with the messages it reads or the tools it calls. Agents act with
  your full WhatsApp permissions; keep send approvals on.
- Account restrictions by WhatsApp for using an unofficial client.
