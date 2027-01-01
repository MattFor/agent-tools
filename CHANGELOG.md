# Changelog

## [Unreleased]

### Added

- `webshot URL... OUT.png --views LIST` loads each page in each size and theme and joins the pictures into one labelled sheet. `--views all` is desktop and phone, light and dark.
- `webshot` reports a page that is wider than its view, with the widest element.

### Changed

- `webshot --full` loads lazy images before it takes the picture.
- `subst` says after a failed edit that the later commands of the same call still run on the old text.
- A `seek -o` outline that is cut to names says how to see the line numbers and comments: a larger `-c` or a smaller folder.

### Fixed

- `webshot --click` hits its element on a page with smooth scrolling.

## [1.3.0] - 12:44 CET 26-12-2026

### Added

- `seek -o` prints the first sentence of the comment or docstring next to each definition.
- `seek -o --depth N` prints a project as a tree. A folder N levels down becomes one line with its number of files and definitions.

### Changed

- `seek -o` on a large project no longer stops after the first files. When the outline is longer than the output budget, it prints only the names in each file, then only the folders. It also says which `-c` value shows everything.
- `seek` reads Python files with Python's own parser.
- `seek -d` prints a definition of any length whole. When it does not fit in the output budget, a note names the `-c` value that shows it.
- `seek` exits with 2 after an error, such as a wrong `-g` pattern or a missing `rg`. Before, it exited with 1, as for no match.

### Fixed

- `seek` finds definitions that it missed before:
  - C and C++: constructors with member initialisers, operators, inline bodies, signatures with `noexcept` or default values, and `typedef struct` names.
  - JavaScript and TypeScript: arrow functions with default values, and methods with the brace on the next line.
  - Swift, Kotlin, Ruby, Vim script, Objective-C and Go: `deinit`, `actor`, `companion object`, `def ==`, `function!`, Objective-C methods and grouped Go types.
- `seek` no longer lists calls, match arms, object fields, Cython variables and Perl documentation as definitions.
- `seek` prints blocks to their last line in more cases: C++ classes with `public:`, signatures over several lines, Ruby methods with `rescue` and Kotlin functions with `=`.
- `seek -d NAME` prints only blocks with that name. Before, a function with a parameter of that name was printed too.
- `seek -d` finds names such as `operator==`, `~Cart` and `save!`.
- `seek` prints a line only once when a function and its class both match, and marks each matching line.
- `seek` keeps one large block within the output budget and lists the matches that it left out.
- `seek` says so when `-g` finds matches only in hidden or ignored files, and when it did not read all files with matches.
- `seek` shows the right lines in a file with single carriage returns, and reads UTF-16 files.
- `seek` no longer fails on a TOML file without tables, a file name that is not UTF-8 or a closed pipe. It refuses a named pipe or a device as PATH.
- `seek` takes a few seconds at most on files with thousands of open braces. Before, it could take minutes.

## [1.2.0] - 11:19 CET 26-12-2026

### Added

- `seek` finds and reads code in one call. It prints each match inside its function, class or section, and `seek -d` prints whole definitions. `seek -o` prints an outline of files.
- `scout` is a read-only search subagent for Claude Code, Codex, Copilot CLI, Grok, Antigravity and Vibe. It runs on a small model where the agent has one. `./install --agents` links it.
- `tmphome` runs a command with a throwaway home: new XDG folders, GnuPG home, runtime folder and temp folder, removed at the end.
- `webshot --attach PORT` works in a page of a running browser or Electron app.
- `waitfor task ID` waits for a background task of Claude Code. `--tail N` prints the last lines of a log, file or task.

### Changed

- `subst` keeps a Markdown file in the layout of `mdfmt` when it was in that layout before the edit.
- `subst` refuses a block whose SEARCH holds a `=======` line. That line ended SEARCH early, and the rest went into the file.
- `on HOST put` and `get` copy a link to a file as that file, as `cp` does. `put` onto a link writes to the file it points at, and so does `get` with a file name as DEST. Before, the link was replaced.
- `on HOST put` exits with 1 when a copy differs from the local file.
- `webshot` talks to the browser over a pipe instead of a local port, and the browser ends when `webshot` is killed.
- `gh-dependabot` no longer takes a user account named `dependabot` or `renovate` for the bot, and merges only the commit whose checks it read. Other names in `--bots` still match user accounts.
- `claude-usage` accepts a `CLAUDE_USAGE_URL` on this machine only.
- `xlab input --when-idle` needs at least 10 seconds on a real desktop.
- `waitfor` checks less often in a long wait: every 0.5 seconds at first, every 10 seconds after 200 seconds. `-i` still sets a fixed pause.

### Fixed

- `check` no longer runs unittest in a repo whose `tests` folder holds no Python tests.
- `on HOST put` and `get` copy files whose names start with `-`. Such a name was read as an option of `tar`, which could run a command.
- `on all` no longer loses the output and exit code of a host that prints bytes that are not text.
- `subst` keeps every edit when one call names a file in two ways, and changes no file when one of them cannot be written.
- `subst` keeps a blank line at the end of REPLACE when it adapts the indentation. `subst -h` shows the block format.
- `mdfmt` leaves `$$` math, HTML comments, `<pre>`, `<script>`, `<style>` and code in nested lists alone, and keeps CRLF line ends. A heading or list right after a table no longer becomes a table row.
- `mdfmt` is fast on very long lines and never leaves half a file.
- `waitfor`, `nbdump`, `jshape`, `droid log` and `postmortem` show control characters as symbols, so that text cannot drive the terminal.
- `transcript` finds sessions whose folder name holds a UUID, and terms with quotes, backslashes or a leading `-`. A damaged record no longer stops a search.
- `transcript` and `postmortem` explain a bad date instead of failing.
- `reclaim` names the command that still runs from a folder, and marks a `~/.cache` folder with disk images, dumps, backups or a pid file for review. Before, it suggested `rm -rf` for both.
- `mdfmt` leaves a table alone when a row has more cells than the header. Before, it added a column.
- `transcript` shows the real folder of a Cursor session when its name holds a `-`.
- `droid` leaves the adb server on when another program uses it by then.
- `reclaim` does not list a `build` or `dist` folder that git tracks. It marks a `~/.cache` folder that holds git checkouts for review, because they can hold unsaved work.

## [1.1.0] - 01:22 CET 20-12-2026

### Added

- `droid` drives an Android phone or emulator over adb: device list, shell, screenshots (`--scale` to resize), taps by on-screen text, app details, install with an OBB check, crash logs, frame rate, wireless pairing, headless emulators. With no device on this machine it runs on a relay machine.
- `xlab input` has `drag` and `scroll` steps. `xlab -d :0 input --when-idle SECS` drives a real desktop: it waits until nobody has used it for SECS, stops with exit code 3 when someone does, and puts the pointer back. `xlab idle` prints the idle time.
- `xlab shot --settle` waits until the screen stops changing, and `xlab shot WIN FILE.png` names the window without `-w`. `xlab up :N` asks for a display number.
- `waitfor ci` takes `-w WORKFLOW`, `--run ID`, `--new` (only runs started after the call, such as after `gh workflow run`) and `--fail-fast`. Failed jobs show the log lines up to their last error, also while the run still goes on. `waitfor -q` prints nothing on success.
- `subst -b DIR` copies each file into DIR before it changes it. A SEARCH block whose indentation differs from the file (spaces for tabs, or a common indent left out) is used when it matches one place only, and REPLACE gets the file's indentation.
- `transcript sessions --since DATE` lists every session written since then. `transcript show --raw` prints whole messages, and `--no-subagents` leaves out subagent sessions.
- `check` puts the project's `.venv` first on PATH, also from a git worktree whose main checkout has it.
- `on HOST -d` also sets `XDG_RUNTIME_DIR` and `XAUTHORITY` when they are missing, and `-t` and `-d` can come before HOST.

### Changed

- `on HOST put` and `get` with one source and a destination that is not a folder copy it under the new name, as `cp` does. Before, they made a folder of that name. A trailing `/` still copies into a folder.

### Fixed

- `xlab input -w` counts coordinates from inside the window border, as `xlab win` and `xlab shot --crop` do. Clicks landed a border width off.
- An `xlab up` display no longer resets when its last client disconnects, so the pointer and root window state stay between commands.
- `transcript` shows dates for Cursor and Grok sessions, and `find --since` finds them.
- `waitfor gone` warns when its pattern looks like a Claude Code task id, which is not a process.
- `on HOST -d` skips displays served by Xvfb, Xephyr or Xvnc, so it finds the desktop while a test display runs.
- `mdfmt` skips a `.md` file that is not UTF-8 text, such as an encrypted one. It stopped with an error before.
- `on HOST -d` takes the D-Bus address that most desktop processes share and whose socket exists. A login helper
  without a bus, a game container or a test session with its own bus no longer hides the desktop's notifications.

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

[1.3.0]: https://github.com/MattFor/agent-tools/releases/tag/v1.3.0
[1.2.0]: https://github.com/MattFor/agent-tools/releases/tag/v1.2.0
[1.1.0]: https://github.com/MattFor/agent-tools/releases/tag/v1.1.0
[1.0.4]: https://github.com/MattFor/agent-tools/releases/tag/v1.0.4
[1.0.3]: https://github.com/MattFor/agent-tools/releases/tag/v1.0.3
[1.0.2]: https://github.com/MattFor/agent-tools/releases/tag/v1.0.2
[1.0.1]: https://github.com/MattFor/agent-tools/releases/tag/v1.0.1
[1.0.0]: https://github.com/MattFor/agent-tools/releases/tag/v1.0.0
