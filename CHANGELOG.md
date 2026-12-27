# Changelog

All notable changes to WA MCP Monitor are listed here. Versions follow
[Semantic Versioning](https://semver.org). Downloads are on the
[releases page](https://github.com/boodyzina/wa-mcp-monitor/releases).

## [1.4.0] - 2026-12-27

### Added

- Export one video, a date range, or all available archived videos from a direct chat or group
  with `download_videos`. WA MCP Monitor saves them to your PC without an app-imposed file size
  or total count limit. Downloads depend on available disk space and whether WhatsApp still
  serves the video.
- Use `video_download_status` to see the output folder and progress, check failures, or cancel.
  Restarting an export skips files already saved.

## [1.3.0] - 2026-12-20

### Added
- A first install asks whether to start the monitor when you sign in to Windows. Updates keep your
  earlier choice.
- The app is listed in Windows **Installed apps** (per user).
- **Settings > Uninstall** stops the monitor and server, removes the sign-in entry and the Installed
  apps entry, and deletes the local app-data folder.

## [1.2.1] - 2026-12-20

### Fixed
- Release file names no longer contain spaces. GitHub turned the spaces into dots, so the names in
  `SHA256SUMS.txt` did not match the downloads.

## [1.2.0] - 2026-12-20

### Added
- First open-source release, built by GitHub Actions from the tagged source and published with
  SHA-256 checksums.
- Bundles [whatsapp-mcp](https://github.com/StephanMeijer/whatsapp-mcp) v0.6.1, built unmodified from
  the pinned upstream source.

[1.4.0]: https://github.com/boodyzina/wa-mcp-monitor/releases/tag/v1.4.0
[1.3.0]: https://github.com/boodyzina/wa-mcp-monitor/releases/tag/v1.3.0
[1.2.1]: https://github.com/boodyzina/wa-mcp-monitor/releases/tag/v1.2.1
[1.2.0]: https://github.com/boodyzina/wa-mcp-monitor/releases/tag/v1.2.0
