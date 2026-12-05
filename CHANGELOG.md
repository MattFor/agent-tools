# Changelog

## [1.0.4] - 00:06 CET 06-12-2026

### Changed

- `webshot` runs the browser in its sandbox. Where the sandbox cannot start, it prints a warning and runs without it.

### Fixed

- `transcript` and `webshot` show control characters from session and page text as symbols, so that text cannot drive the terminal.
- `on HOST get` unpacks only the files asked for.
- `on HOST get` with several files given by relative paths copies all of them.

## [1.0.3] - 18:27 CET 05-12-2026

### Fixed

- `postmortem` scans the whole boot for the last writes, and reads the logs and agent sessions before the last write it finds. A freeze left for hours before the reboot now shows them too.
- `postmortem` always shows kernel lines and warnings, and folds repeated messages that differ only in addresses or ids.
- `transcript sessions --at` also lists sessions resumed since that time.

## [1.0.2] - 18:14 CET 05-12-2026

### Fixed

- `postmortem` runs on Android, where the boot time cannot be read: it asks for `--end` instead of failing.
- `postmortem` lists agent sessions also when run with `sudo`.
- `transcript find --since` takes the date in local time, like the times it prints.

## [1.0.1] - 18:05 CET 05-12-2026

### Fixed

- `postmortem` no longer shows the NVMe power setting on machines without an NVMe drive.

## [1.0.0] - 17:56 CET 05-12-2026

### Added

- First release.
- `subst`: SEARCH/REPLACE edits from stdin, several files per call, `...` ranges, all-or-nothing.
- `transcript`: lists, searches and shows Claude Code, Codex, Copilot, Antigravity, Cursor, Vibe and Grok sessions, and recovers their tool calls. `sessions --at TIME` lists the sessions written in the hour before a moment. Times are local.
- `on`: runs commands and copies files on your other machines, one or all.
- `waitfor`: waits for a URL, port, process, log line, file, GitHub Actions run or any command.
- `tui`, `xlab` and `webshot`: drive a terminal app, a desktop app on a private display, or a web page.
- `check`: runs a repo's format, lint and test steps, one line each.
- `reclaim`: ranks disk space that can be freed safely.
- `gh-dependabot` and `forge-diff`: bot pull requests, and GitHub against Codeberg mirrors.
- `claude-usage`: Claude subscription limits with reset times.
- `jshape`, `mdfmt` and `nbdump`: JSON structure, Markdown tables laid out like JetBrains IDEs, notebook cells and errors.
- `postmortem`: after a freeze, crash or power-off, shows how the last boot ended, the last write on each disk, files whose data never reached the disk, the logs before the end, and the logins and agent sessions still open.

[1.0.4]: https://github.com/MattFor/agent-tools/releases/tag/v1.0.4
[1.0.3]: https://github.com/MattFor/agent-tools/releases/tag/v1.0.3
[1.0.2]: https://github.com/MattFor/agent-tools/releases/tag/v1.0.2
[1.0.1]: https://github.com/MattFor/agent-tools/releases/tag/v1.0.1
[1.0.0]: https://github.com/MattFor/agent-tools/releases/tag/v1.0.0
