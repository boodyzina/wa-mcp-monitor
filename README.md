<div align="center">

<img src="store/Assets/Square150.png" width="88" height="88" alt="WA MCP Monitor icon">

# WA MCP Monitor

### WhatsApp MCP server for Windows: connect Claude Code, Codex and other AI agents to your WhatsApp in 2 minutes

One installer. No Python, no Go, no Docker, no terminal. Scan a QR code, copy one command, and your AI agent can read, search and send your WhatsApp messages, all from your own PC.

[![Latest release](https://img.shields.io/github/v/release/boodyzina/wa-mcp-monitor?label=download&color=2ea043)](https://github.com/boodyzina/wa-mcp-monitor/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/boodyzina/wa-mcp-monitor/total?color=2ea043)](https://github.com/boodyzina/wa-mcp-monitor/releases)
[![Build](https://github.com/boodyzina/wa-mcp-monitor/actions/workflows/build.yml/badge.svg)](https://github.com/boodyzina/wa-mcp-monitor/actions/workflows/build.yml)
[![Platform: Windows 10 | 11](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D4)](#requirements)
[![MCP: Streamable HTTP](https://img.shields.io/badge/MCP-Streamable%20HTTP-6f42c1)](https://modelcontextprotocol.io)
[![License: MPL-2.0](https://img.shields.io/badge/license-MPL--2.0-blue)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/boodyzina/wa-mcp-monitor?style=social)](https://github.com/boodyzina/wa-mcp-monitor/stargazers)

**[Download for Windows](https://github.com/boodyzina/wa-mcp-monitor/releases/latest/download/WhatsApp-MCP-Monitor.exe)** ·
[Website](https://boodyzina.github.io/wa-mcp-monitor/) ·
[Quick start](#quick-start) ·
[Connect an agent](#connect-your-ai-agent) ·
[Tools](#all-33-tools) ·
[FAQ](#faq)

<img src="docs/images/overview.png" width="720" alt="WA MCP Monitor showing WhatsApp connected, the local MCP server running and MCP access verified">

</div>

---

## Table of contents

- [What is WA MCP Monitor?](#what-is-wa-mcp-monitor)
- [Features](#features)
- [What you can ask your agent](#what-you-can-ask-your-agent)
- [Quick start](#quick-start)
- [Connect your AI agent](#connect-your-ai-agent)
  - [Claude Code](#claude-code) · [OpenAI Codex](#openai-codex) · [Other MCP clients](#other-mcp-clients)
- [All 33 tools](#all-33-tools)
- [How it works](#how-it-works)
- [Security and privacy](#security-and-privacy)
- [Make your agent read-only or ask before sending](#make-your-agent-read-only-or-ask-before-sending)
- [Using the app](#using-the-app)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)
- [Build from source](#build-from-source)
- [Contributing](#contributing)
- [Credits](#credits)
- [License](#license)

---

## What is WA MCP Monitor?

**WA MCP Monitor** is a free, open-source Windows tray app that runs a local
[Model Context Protocol (MCP)](https://modelcontextprotocol.io) server for your personal WhatsApp
account. MCP is the open standard AI assistants use to call tools. Once it is running, any MCP client
on your PC (Claude Code, OpenAI Codex, VS Code, Cursor and others) gets **33 WhatsApp tools**: list
chats, read and search messages, catch up on what you missed, send texts, photos, polls and locations,
react, download media, and more.

Running a WhatsApp MCP server usually means installing Go, Python or Docker, building from source,
managing tokens and keeping a terminal open. WA MCP Monitor does all of that for you:

| | Do-it-yourself WhatsApp MCP server | **WA MCP Monitor** |
|---|---|---|
| Install | Toolchains, build steps, terminal | **One `.exe`, no admin rights** |
| Link WhatsApp | QR code in a terminal or log | **QR code in a window, with steps** |
| Access token | Generate, store and pass it yourself | **Created for you, encrypted with Windows DPAPI** |
| Keep it running | Your job | **Tray app, optional start at Windows sign-in, auto restart** |
| Connect an agent | Write the config by hand | **Copy-paste command for Claude Code and Codex** |
| Status | Read logs | **Live checks: server, WhatsApp link, MCP access** |
| Uninstall | Find and delete files | **Settings > Uninstall, or Windows Installed apps** |

The WhatsApp side is the open-source [whatsapp-mcp](https://github.com/StephanMeijer/whatsapp-mcp)
server (built on [whatsmeow](https://github.com/tulir/whatsmeow)). WA MCP Monitor bundles a pinned
release with local video export support.

## Features

- **One-click install.** A single per-user installer. Nothing to compile, no administrator rights,
  no Python or Go on your PC.
- **Guided QR pairing.** Links your phone as a WhatsApp *linked device*, exactly like WhatsApp Web
  or WhatsApp Desktop.
- **Local and private.** The MCP endpoint `http://127.0.0.1:18457/mcp` listens on this PC only.
  No cloud relay, no telemetry, no analytics, no update checks. See the [privacy policy](PRIVACY.md).
- **Protected by a token.** A random bearer token is created on first run and stored encrypted for
  your Windows account with DPAPI. Agents get it through a small *headers helper*, so the token never
  appears in plain text in your agent's config file.
- **Agent setup built in.** Ready-made configuration for **Claude Code** and **OpenAI Codex**, plus
  the details any other Streamable HTTP MCP client needs.
- **Live connection checks.** See at a glance whether the local server is running, WhatsApp is linked
  and MCP access works. An activity log records status changes (never message content).
- **Runs in the background.** Lives in the notification area, can start at Windows sign-in, and
  restarts the server if it stops.
- **Full local archive.** After linking, WhatsApp syncs your recent history to a local SQLite archive
  with full-text search, so agents can search messages even while your phone is offline.
- **Video export.** Save individual videos or all available videos from a chat or group directly to
  your PC. The export runs in the background and reports progress and failures.
- **Switch accounts.** Link a different phone while keeping each account's archive separate.
- **Verified builds.** Every release is built by [GitHub Actions](.github/workflows/build.yml) from the
  tagged source and published with SHA-256 checksums. The app checks the server's SHA-256 before
  starting it.
- **Clean uninstall.** Removes the app, its sign-in entry and all of its data.

## What you can ask your agent

Once connected, just talk to your agent in plain language. A few ideas:

**Catch up**
- *"What did I miss on WhatsApp today? Summarise each chat in one line."*
- *"Which messages from the last 3 days still need a reply from me?"*
- *"Summarise the family group since Friday and list any plans or dates mentioned."*

**Find things**
- *"Find the address Sarah sent me last month."*
- *"Download all available videos from the Family group last month."*
- *"Search my chats for the Wi-Fi password."*
- *"Show me every message that mentions the invoice, with the date and who sent it."*
- *"Download the PDF Ahmed sent yesterday and tell me what it says."*

**Act**
- *"Reply to Mum: I'll be there at 7."*
- *"Send a poll to the team group: Friday or Saturday for the meetup?"*
- *"React with 👍 to John's last message."*
- *"Who has read the message I sent to the project group?"*

**Combine with your other tools**
- *"Read the bug report Alex sent on WhatsApp and open a GitHub issue for it."* (Claude Code or Codex in a repo)
- *"Turn the supplier's WhatsApp messages from this week into a table of prices."*
- *"Draft a reply to every unanswered customer message, but don't send anything until I approve."*

> [!TIP]
> Start with read-only questions. Your agent should ask before sending anything; see
> [Make your agent read-only or ask before sending](#make-your-agent-read-only-or-ask-before-sending).

## Quick start

### Requirements

- Windows 10 or Windows 11 (64-bit)
- WhatsApp on your phone (Android or iPhone)
- An MCP client, for example [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) or
  [OpenAI Codex](https://github.com/openai/codex)

### 1. Install

1. Download **[WhatsApp-MCP-Monitor.exe](https://github.com/boodyzina/wa-mcp-monitor/releases/latest/download/WhatsApp-MCP-Monitor.exe)**
   from the [latest release](https://github.com/boodyzina/wa-mcp-monitor/releases/latest).
2. Run it. If Windows SmartScreen says *"Windows protected your PC"*, choose **More info > Run anyway**
   (releases are not code-signed yet; see [Verify your download](#verify-your-download)).
3. Choose whether the monitor should start when you sign in to Windows. You can change this later.

The app installs for your Windows account only, to `%LOCALAPPDATA%\WhatsAppMCP`, and appears in the
notification area (system tray).

### 2. Link WhatsApp

<img src="docs/images/qr-pairing.png" width="560" alt="Link your phone screen with QR code and steps">

1. In the monitor, select **Show QR code**.
2. On your phone, open WhatsApp:
   - **Android:** tap the **⋮ menu > Linked devices > Link a device**.
   - **iPhone:** tap **Settings > Linked devices > Link a device**.
3. Point your phone at the QR code.

The overview turns green when **Local server**, **WhatsApp** and **MCP access** all show as ready.
WhatsApp then syncs your recent history to the local archive; this can take a few minutes.

### 3. Connect your agent

Open **Agent setup** in the monitor, pick your client, select **Copy**, and run or paste the result.
Details for each client are [below](#connect-your-ai-agent). Then ask your agent:

> *"Run connection_status on WhatsApp."*

If it answers that WhatsApp is connected, you're done. 🎉

## Connect your AI agent

<img src="docs/images/agent-setup.png" width="640" alt="Agent setup screen with a ready-to-copy Claude Code command">

Every client needs two things:

| Setting | Value |
|---|---|
| Transport | MCP **Streamable HTTP** |
| URL | `http://127.0.0.1:18457/mcp` |
| Header | `Authorization: Bearer <token>` |

The monitor never shows the token. Instead, it installs a **headers helper** that prints the header
for the signed-in Windows user:

```powershell
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "$env:LOCALAPPDATA\WhatsAppMCP\whatsapp-mcp-headers.ps1"
```

Clients that support a headers helper (Claude Code and Codex) run this command themselves each time
they connect, so the token is never written to their config. **Always copy the exact command from
the Agent setup screen**, because it contains the full path for your PC.

### Claude Code

1. In the monitor, open **Agent setup > Claude Code** and select **Copy**.
2. Open **PowerShell 7** in a project folder you trust and paste the command. It looks like this:

   ```powershell
   $mcp = @'
   {"type": "http", "url": "http://127.0.0.1:18457/mcp",
    "headersHelper": "powershell.exe -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File \"C:\\Users\\you\\AppData\\Local\\WhatsAppMCP\\whatsapp-mcp-headers.ps1\""}
   '@
   claude mcp add-json --scope local whatsapp-mcp $mcp
   ```

3. Start Claude Code in that folder, run `/mcp` and check that **whatsapp-mcp** is connected.
4. Ask: *"Run connection_status on WhatsApp."*

`--scope local` connects WhatsApp for this project only. Use `--scope user` to make it available in
every project. Claude Code asks before each tool call unless you allow it; see
[read-only mode](#make-your-agent-read-only-or-ask-before-sending).

### OpenAI Codex

1. In the monitor, open **Agent setup > Codex** and select **Copy**.
2. Add the block to `~/.codex/config.toml` (`%USERPROFILE%\.codex\config.toml`), replacing any
   existing `whatsapp-mcp` entry:

   ```toml
   [mcp_servers.whatsapp-mcp]
   url = "http://127.0.0.1:18457/mcp"
   http_headers_helper = "powershell.exe -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File \"C:\\Users\\you\\AppData\\Local\\WhatsAppMCP\\whatsapp-mcp-headers.ps1\""
   ```

3. Start a new Codex session and ask it to run `connection_status`.

### Other MCP clients

Any client that supports **Streamable HTTP** with custom headers can connect. If your client supports
a headers command, point it at the helper above. If it only accepts a fixed header, you have to give
it the token itself:

> [!CAUTION]
> A fixed header stores your token in that client's settings. Anyone who can read that file can read
> and send your WhatsApp messages while the monitor runs. Prefer clients with a headers helper or
> secure input, and **never paste the token into a chat**.

<details>
<summary><b>VS Code (GitHub Copilot agent mode)</b></summary>

VS Code can prompt for the token once and keep it in its secret storage. Create `.vscode/mcp.json`:

```json
{
  "inputs": [
    { "type": "promptString", "id": "wa-mcp-token", "description": "WA MCP token", "password": true }
  ],
  "servers": {
    "whatsapp": {
      "type": "http",
      "url": "http://127.0.0.1:18457/mcp",
      "headers": { "Authorization": "Bearer ${input:wa-mcp-token}" }
    }
  }
}
```

</details>

<details>
<summary><b>Cursor, Windsurf and other clients with a fixed header</b></summary>

Most clients use an `mcpServers` block like this (Cursor: `%USERPROFILE%\.cursor\mcp.json`):

```json
{
  "mcpServers": {
    "whatsapp": {
      "url": "http://127.0.0.1:18457/mcp",
      "headers": { "Authorization": "Bearer PASTE_TOKEN_HERE" }
    }
  }
}
```

</details>

<details>
<summary><b>Clients that only support stdio (via <code>mcp-remote</code>)</b></summary>

[`mcp-remote`](https://www.npmjs.com/package/mcp-remote) bridges a stdio client to an HTTP server
and needs [Node.js](https://nodejs.org):

```json
{
  "mcpServers": {
    "whatsapp": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "http://127.0.0.1:18457/mcp",
               "--header", "Authorization:${WA_MCP_AUTH}"],
      "env": { "WA_MCP_AUTH": "Bearer PASTE_TOKEN_HERE" }
    }
  }
}
```

</details>

<details>
<summary><b>Getting the token for a fixed header</b></summary>

Run the headers helper in PowerShell on the same Windows account. It prints
`{"Authorization":"Bearer …"}`; the part after `Bearer ` is the token. Copy it straight into your
client's secure input and clear your terminal afterwards.

</details>

These client configurations follow each client's documented format but are not tested by this
project. If one works (or doesn't) for you, please
[open an issue](https://github.com/boodyzina/wa-mcp-monitor/issues) so we can mark it as verified.

## All 33 tools

These are the tools your agent sees. Read tools only use the local archive or ask WhatsApp for
information; write tools change something on WhatsApp.

### Read and search

| Tool | What it does |
|---|---|
| `connection_status` | Connected, paired or waiting for a QR scan. The safe first test. |
| `list_chats` | Chats, pinned first, then by recent activity; filter by name or JID; include or list only archived chats |
| `list_messages` | A chat's messages, newest first, with paging or a jump to a date; shows delivery status, polls, locations and contact cards |
| `search_messages` | Full-text search across text, captions, polls, location names and contact cards |
| `recent_messages` | Everything since a given time across all chats, grouped per chat ("what did I miss?") |
| `message_context` | The conversation around one message, for example a search hit |
| `message_receipts` | Who received, read or played one of your messages, with times |
| `poll_results` | A poll's options, vote counts and who chose each |
| `fetch_older_messages` | Ask your phone for older messages in a chat (up to 50 per call; phone must be online) |
| `get_media` | Download a photo, video, voice note or document (up to 16 MB; images are shown to the agent) |
| `download_videos` | Save a single video or all available archived videos from a direct chat or group to disk, with optional date filtering |
| `video_download_status` | Check the latest export's progress, saved folder and failures, or cancel it |
| `list_status_updates` | Status updates (stories), grouped by person, by default from the last 24 hours |
| `list_calls` | Incoming calls: who, audio or video, when, and whether answered, rejected or missed |

### Contacts and groups

| Tool | What it does |
|---|---|
| `search_contacts` | Look up people in your address book |
| `check_number` | Check whether phone numbers are on WhatsApp (up to 10 per call; not for bulk lookups) |
| `contact_info` | A contact's about text, business name and whether they have a profile picture |
| `get_profile_picture` | A contact's or group's profile picture |
| `group_info` | A group's description, settings and members with admin roles |

### Send and act

| Tool | What it does |
|---|---|
| `send_message` | Send a text to a chat or phone number, optionally as a reply |
| `send_media` | Send a photo, video, audio file or document (up to 16 MB) |
| `send_location` | Send a location pin with an optional name and address |
| `send_contact` | Send a contact card |
| `send_poll` | Send a poll with 2 to 12 options, single or multiple choice |
| `forward_message` | Forward an archived message to another chat |
| `react` | React to a message with an emoji, or remove a reaction |
| `edit_message` | Edit one of your own messages within 20 minutes |
| `delete_message` | Delete one of your own messages for everyone |
| `post_status` | Post a text, photo or video status update to your status audience |
| `mark_read` | Mark a chat as read on all your devices |
| `set_chat_state` | Archive, pin or mute a chat, synced to your phone |
| `set_disappearing_timer` | Turn disappearing messages on (24h, 7d, 90d) or off for a chat |
| `reject_call` | Decline a call that is still ringing |

Full details are in the upstream [whatsapp-mcp tool reference](https://github.com/StephanMeijer/whatsapp-mcp#tools).
Group administration tools (create, leave, change members) exist upstream but are **turned off** in
this app, because removing people or leaving a group can't be undone by an agent.

### Download videos

Ask your agent to “download all available videos from the Family group” or give it a single
message or date range. The export runs in the background and saves videos under the app profile's
`Video Downloads` folder. The status tool returns the exact folder, counts and any failure report.
WA MCP Monitor applies no file-size or total-count cap to this export. It needs enough free disk
space and a media reference in the local archive. WhatsApp must still serve the video. If the
archive is missing older messages, your agent can request older history from your linked phone
before starting the export. Repeating an export skips files already saved.

## How it works

```mermaid
flowchart LR
    subgraph PC["Your Windows PC"]
        A["AI agent<br/>(Claude Code, Codex, …)"] -- "MCP over HTTP<br/>127.0.0.1:18457 + token" --> S["whatsapp-mcp.exe<br/>local MCP server"]
        M["WA MCP Monitor<br/>(tray app)"] -- "starts, checks, restarts" --> S
        S --- D[("Local archive<br/>SQLite + full-text search")]
        H["Headers helper<br/>(DPAPI token)"] -. "Authorization header" .-> A
    end
    S <-- "WhatsApp Web protocol<br/>(linked device)" --> W["WhatsApp servers"]
    W <--> P["Your phone"]
```

1. The **monitor** (Python, with a native WPF window) installs and supervises the server. It verifies
   the server's SHA-256 before every start, starts it hidden with a private token, and checks the
   server, the WhatsApp link and MCP access every few seconds.
2. The **server** (`whatsapp-mcp.exe`, Go) links to WhatsApp as a linked device, archives messages to
   SQLite and serves the MCP tools on `127.0.0.1` only.
3. Your **agent** connects over MCP Streamable HTTP. It reads the token through the headers helper,
   which decrypts it with Windows DPAPI for your account only.

Files on your PC (all in `%LOCALAPPDATA%\WhatsAppMCP`):

| Path | Contents |
|---|---|
| `whatsapp-mcp.exe` | The MCP server |
| `whatsapp-mcp-headers.ps1` | The headers helper for agents |
| `token.dpapi` | The access token, encrypted for your Windows account |
| `data\` | Linked-device session and the message archive |

## Security and privacy

- **Local only.** The server binds to `127.0.0.1`, so other computers on your network can't reach it.
- **Token required.** Every MCP request needs the bearer token. It is random, created on first run and
  stored with DPAPI, so other Windows users on the same PC can't decrypt it.
- **No data leaves your PC** except WhatsApp's own traffic for the account you link. No telemetry,
  analytics, crash reports or update checks. The activity log stores status changes, never messages.
- **Integrity checked.** The app refuses to start a server whose SHA-256 doesn't match the one it was
  built with.
- **Your agent is the boundary.** Any agent you connect can read your chats and send as you. A cloud AI
  assistant sends what it reads to its provider. Only connect agents you trust, and keep approvals on
  for sending.

Read the full [privacy policy](PRIVACY.md) and [security policy](SECURITY.md).

## Make your agent read-only or ask before sending

The monitor makes all 33 tools above available. Control what your agent may do in the agent itself.

**Claude Code:** by default it asks before every MCP tool call. To allow reading freely and block
writes entirely, add this to `.claude/settings.json` (project) or `~/.claude/settings.json` (all
projects):

```json
{
  "permissions": {
    "allow": [
      "mcp__whatsapp-mcp__connection_status",
      "mcp__whatsapp-mcp__list_chats",
      "mcp__whatsapp-mcp__list_messages",
      "mcp__whatsapp-mcp__search_messages",
      "mcp__whatsapp-mcp__recent_messages",
      "mcp__whatsapp-mcp__message_context",
      "mcp__whatsapp-mcp__search_contacts",
      "mcp__whatsapp-mcp__group_info"
    ],
    "deny": [
      "mcp__whatsapp-mcp__send_message",
      "mcp__whatsapp-mcp__send_media",
      "mcp__whatsapp-mcp__send_location",
      "mcp__whatsapp-mcp__send_contact",
      "mcp__whatsapp-mcp__send_poll",
      "mcp__whatsapp-mcp__forward_message",
      "mcp__whatsapp-mcp__react",
      "mcp__whatsapp-mcp__edit_message",
      "mcp__whatsapp-mcp__delete_message",
      "mcp__whatsapp-mcp__post_status",
      "mcp__whatsapp-mcp__mark_read",
      "mcp__whatsapp-mcp__set_chat_state",
      "mcp__whatsapp-mcp__set_disappearing_timer",
      "mcp__whatsapp-mcp__reject_call"
    ]
  }
}
```

Remove a line from `deny` to let the agent use that tool again (it will still ask first, unless you
also add it to `allow`). The names assume you added the server as `whatsapp-mcp`, as the monitor does.

**Codex and other clients:** keep tool-call approval on in the client's settings, and review every
send before you approve it.

## Using the app

| Screen | What it's for |
|---|---|
| **Overview** | Status of the local server, WhatsApp link and MCP access; link or reconnect WhatsApp |
| **Agent setup** | Copy-paste configuration for Claude Code, Codex and other clients |
| **Activity** | Status changes since the monitor started (no message content) |
| **Settings** (gear) | Start with Windows, disconnect, switch account, uninstall |

<img src="docs/images/activity.png" width="560" alt="Activity log showing the monitor starting, the server running and WhatsApp connected">

- **Closing the window** keeps the monitor running in the notification area. Use the tray icon to
  reopen it or exit.
- **Disconnect** (bottom right) stops the server and keeps your WhatsApp link. Agents lose access until
  you select **Reconnect**.
- **Switch account** links another phone and keeps the previous account's archive separate.

### Update

Download the [latest release](https://github.com/boodyzina/wa-mcp-monitor/releases/latest) and run it.
Updates keep your WhatsApp link, archive, token and startup choice. Select **Watch > Custom >
Releases** at the top of this page to be notified of new versions.

### Uninstall

Use **Settings > Uninstall** in the app, or Windows **Settings > Apps > Installed apps > WhatsApp MCP
Monitor**. This stops the server, removes the sign-in entry and deletes `%LOCALAPPDATA%\WhatsAppMCP`,
including the WhatsApp link and saved messages. Then, on your phone, open **Linked devices** and log
out the PC.

### Verify your download

Releases are not code-signed yet, so Windows SmartScreen may warn you. Every file is built by
[GitHub Actions](https://github.com/boodyzina/wa-mcp-monitor/actions/workflows/build.yml) from the tagged
source, and each release lists SHA-256 checksums in `SHA256SUMS.txt`. Compare them:

```powershell
Get-FileHash .\WhatsApp-MCP-Monitor.exe -Algorithm SHA256
```

The hash must match the line for `WhatsApp-MCP-Monitor.exe` in that release's `SHA256SUMS.txt`.

## Troubleshooting

<details>
<summary><b>The agent can't connect, or <code>/mcp</code> shows "failed"</b></summary>

1. Open the monitor. All three checks on **Overview** should be green.
2. If the server is stopped, select **Start server**, **Reconnect** or **Retry now** on Overview. If it
   keeps failing, the message on Overview and the **Activity** page say why.
3. Make sure you copied the command from **Agent setup** on this PC and Windows account: the helper
   path and the token are per user.
4. In Claude Code, run `/mcp` and reconnect, or restart Claude Code. In Codex, start a new session.
5. Check that nothing else uses port `18457`:
   `Get-NetTCPConnection -LocalPort 18457 -ErrorAction SilentlyContinue`

</details>

<details>
<summary><b>The QR code doesn't appear or keeps expiring</b></summary>

QR codes expire after a short time. Select **Show QR code** again to get a new one, and scan it
quickly. If WhatsApp says it can't link a device, check that your phone has internet access and that
you haven't reached WhatsApp's limit on linked devices.

</details>

<details>
<summary><b>WhatsApp shows "Waiting for scan" again after it worked</b></summary>

WhatsApp logged this device out, for example because it was removed under **Linked devices** on your
phone, or the phone wasn't used for a long time. Link it again with a new QR code.

</details>

<details>
<summary><b>The agent can't find old messages</b></summary>

The archive starts with the history WhatsApp syncs when you link, and grows from then on while the
monitor runs. Ask the agent to use `fetch_older_messages` for a chat; your phone must be online.

</details>

<details>
<summary><b>Windows SmartScreen or antivirus blocks the installer</b></summary>

Unsigned new apps often trigger SmartScreen. [Verify the checksum](#verify-your-download), then choose
**More info > Run anyway**. If your antivirus flags it, please
[open an issue](https://github.com/boodyzina/wa-mcp-monitor/issues) with the product name and the detection.

</details>

<details>
<summary><b>The headers helper fails with an execution policy error</b></summary>

The helper is run with `-ExecutionPolicy RemoteSigned`. If your organisation enforces a stricter
policy with Group Policy, ask your administrator, or use a client with secure token input instead.

</details>

## FAQ

### What is an MCP server for WhatsApp?
An MCP (Model Context Protocol) server exposes tools that AI assistants can call. A WhatsApp MCP server
gives an assistant tools such as `list_chats`, `search_messages` and `send_message` for your WhatsApp
account, so you can ask it things like *"what did I miss today?"* in plain language.

### Is it free?
Yes. WA MCP Monitor is free and open source under the [MPL-2.0](LICENSE) licence. You pay only for
the AI agent you choose to use, if it costs anything.

### Does it use the official WhatsApp Business API?
No. It links to your **personal** WhatsApp account as a linked device, like WhatsApp Web, using the
unofficial [whatsmeow](https://github.com/tulir/whatsmeow) library. You don't need a Meta developer
account, a business number or API fees.

### Is my WhatsApp account safe?
Using an unofficial client is against WhatsApp's Terms of Service, and WhatsApp can suspend accounts
that use them, especially for automated or bulk messaging. To reduce the risk: use it for your own
everyday messages, don't send bulk or unsolicited messages, don't look up large lists of numbers, and
keep approvals on so your agent can't send without you. The risk is yours.

### Do I need to keep my phone on?
No. Linked devices work while your phone is offline. WhatsApp may log out linked devices if your phone
isn't used for a long time (around 14 days). `fetch_older_messages` needs the phone online.

### Does it work on macOS or Linux?
This app is Windows-only. On macOS, Linux or a server, run the upstream
[whatsapp-mcp](https://github.com/StephanMeijer/whatsapp-mcp) server directly (it supports Docker and
systemd).

### Which AI agents does it work with?
Any MCP client that supports Streamable HTTP with an `Authorization` header: Claude Code and OpenAI
Codex have built-in setup in the app; VS Code, Cursor, Windsurf and others work with a fixed header;
stdio-only clients can use `mcp-remote`. See [Connect your AI agent](#connect-your-ai-agent).

### Can I use it with Claude Desktop or ChatGPT on the web?
Web and cloud apps can't reach `127.0.0.1` on your PC. Desktop apps that run local MCP servers over
stdio can connect through [`mcp-remote`](#other-mcp-clients). Exposing the server to the internet is not
supported by this app.

### Does it send my messages to anyone?
The app sends nothing anywhere except to WhatsApp. **Your AI agent** decides what happens to messages
it reads; a cloud AI model receives the content you ask it to process. See [PRIVACY.md](PRIVACY.md).

### Can I use more than one WhatsApp account?
One at a time. **Settings > Switch account** links another phone and keeps each account's archive
separate.

### Can my agent create groups or remove people?
No. Group administration tools are turned off in this app. Your agent can read group info and send
messages to groups you're in.

### Can it send voice notes, images and documents?
Yes, with `send_media` (up to 16 MB). Use `get_media` for inline attachments or `download_videos`
to save videos directly to disk.

### Does it handle WhatsApp calls?
It can list incoming calls and decline one that is ringing. It can't make or answer calls.

### Where is my data stored and how do I delete it?
In `%LOCALAPPDATA%\WhatsAppMCP`. [Uninstall](#uninstall) deletes it all; then log out the PC under
Linked devices on your phone.

### Why is the app not signed?
Code signing certificates cost money, and the project's application for free open-source signing was
not approved. Builds are reproducible from public source through GitHub Actions and published with
checksums. Signing is planned.

## Build from source

**Requirements:** Windows 10 or 11 (x64), Python 3.12, PyInstaller 6.22.3, Go 1.27, Git, and the .NET
Framework 4.8 C# compiler that ships with Windows.

```powershell
git clone https://github.com/boodyzina/wa-mcp-monitor.git
cd wa-mcp-monitor
python -m pip install pyinstaller==6.22.3
./build-fast-monitor.ps1
```

The installer lands in `build/installer`. The build:

1. Builds `whatsapp-mcp.exe` from the source pinned in [server/upstream.json](server/upstream.json)
   with the local video export changes ([server/build-server.ps1](server/build-server.ps1)).
2. Builds the window (`ui/`) and the Python monitor, which pins the SHA-256 of the server it ships with.
3. Wraps everything into a one-file installer.

### Project layout

| Path | What's there |
|---|---|
| [`whatsapp-monitor.pyw`](whatsapp-monitor.pyw) | Monitor: starts and checks the server, talks MCP |
| [`monitor_controller.py`](monitor_controller.py) | Bridges the monitor and the window |
| [`whatsapp_setup.py`](whatsapp_setup.py) | Install, sign-in startup, uninstall |
| [`whatsapp_tray.py`](whatsapp_tray.py) | Notification-area icon |
| [`ui/`](ui) | Native WPF window (C#, XAML) |
| [`server/`](server) | Pinned upstream server and its build script |
| [`whatsapp-mcp-headers.ps1`](whatsapp-mcp-headers.ps1) | Headers helper for agents |
| [`.github/workflows/build.yml`](.github/workflows/build.yml) | CI build and release |

## Contributing

Bug reports, client configurations, translations and pull requests are welcome. Read
[CONTRIBUTING.md](CONTRIBUTING.md) to get started, and report security issues privately as described
in [SECURITY.md](SECURITY.md).

If WA MCP Monitor is useful to you, **please give it a ⭐**. It helps other people find it.

## Credits

- [whatsapp-mcp](https://github.com/StephanMeijer/whatsapp-mcp) by Stephan Meijer: the MCP server this
  app runs.
- [whatsmeow](https://github.com/tulir/whatsmeow) by Tulir Asokan: the Go WhatsApp Web library.
- [Model Context Protocol](https://modelcontextprotocol.io): the open standard that connects agents to
  tools.

## License

[MPL-2.0](LICENSE). The bundled server and other third-party components keep their own licences,
listed in [Open-source notices.txt](Open-source%20notices.txt).

<sub>Keywords: WhatsApp MCP server, WhatsApp MCP for Windows, connect Claude to WhatsApp, Claude Code
WhatsApp, Codex WhatsApp, WhatsApp AI assistant, WhatsApp AI agent, Model Context Protocol, MCP server
Windows, read WhatsApp messages with AI, summarise WhatsApp chats, WhatsApp automation, whatsmeow.</sub>
