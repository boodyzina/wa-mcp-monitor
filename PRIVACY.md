# Privacy policy

WA MCP Monitor runs entirely on your own PC. The project has no servers and collects no data: no
telemetry, no analytics, no crash reports, no update checks.

## What connects to the internet

Only the bundled WhatsApp server (`whatsapp-mcp.exe`), and only to WhatsApp, for the account you link
by scanning the QR code. It works like WhatsApp Web: it sends and receives your messages, contacts and
media through WhatsApp's servers. WhatsApp's own [privacy policy](https://www.whatsapp.com/legal/privacy-policy)
applies to that traffic.

## What stays on your PC

Everything is stored in your Windows profile, in `%LOCALAPPDATA%\WhatsAppMCP` (Microsoft Store edition:
the app's own package folder), with access limited to your account:

- the linked-device session and the messages, contacts and media the server receives;
- explicitly exported videos and their download failure reports in the profile's `Video Downloads` folder;
- the local access token, encrypted with Windows DPAPI for your account;
- a short startup log with timings only (no messages, errors or account details).

## Who can use your messages

The MCP endpoint listens on `127.0.0.1` only, so other computers cannot reach it, and every request
needs the local access token. You decide which AI agents get the token. Any agent you connect can read
and send WhatsApp messages on your behalf, and what it does with them is governed by that agent's own
privacy policy (for example, a cloud AI assistant sends the content it reads to its provider).

Your contacts' messages are part of your WhatsApp data. Only connect agents you trust with them.

## Removing your data

Uninstall the app with **Settings > Uninstall** in the app, or in Windows **Settings > Apps > Installed
apps**. This deletes `%LOCALAPPDATA%\WhatsAppMCP` with everything listed above and removes the sign-in
entry. Then unlink the device in WhatsApp on your phone (Settings > Linked devices).

## Contact

Open an issue at <https://github.com/boodyzina/wa-mcp-monitor/issues>.
