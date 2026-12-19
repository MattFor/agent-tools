# Shortcut tools (agent-tools)

Use these instead of writing the same heredoc, loop or ssh line again. Each has `-h`.

- **Edit files from the shell** (several hunks, several files, or over ssh): `subst [FILE]` reads
  `<<<<<<< SEARCH` / `=======` / `>>>>>>> REPLACE` blocks on stdin; a path line above a block picks the
  file for it and the blocks after it. SEARCH is exact text (may be part of a line) and must match once
  (`-a`: every match); a SEARCH line of only `...` skips to the lines below it, so a long range is replaced
  without retyping it. One failing block writes nothing; `-n` shows the diff. Not a Python replace or slice
  heredoc, nor a long `sed -i`.
- **Past sessions** (Claude Code, Codex, Copilot, Antigravity, Cursor, Vibe): `transcript find TERM… [--role user|assistant|tool|result] [-a codex] [-p FOLDER] [--since DATE]`,
  `transcript sessions`, `transcript show ID`, `transcript tools ID --grep RE --full` (recover a command as it was run).
- **Other machines**: `on HOST [-t SECS] 'cmd'` (stdin and exit code pass through), `on HOST put SRC… DIR` /
  `get` (prints sha256 vs local), `on all 'cmd'`, `-d` for the desktop's DISPLAY/DBUS, `on -l` lists hosts.
- **Waiting**: `waitfor [-t SECS] http URL | port N | proc PAT | gone PID|PAT | log FILE RE | file PATH | ci | -- CMD`
  (`-- 'a | b'`: one argument is a shell string). Exit 124 on timeout. Never a hand-written
  `until …; sleep` loop, `sleep N; cmd` or `time.sleep`.
- **TUIs** in a private tmux: `tui start NAME -- CMD`, `tui keys NAME Down Enter`, `tui type NAME text`,
  `tui wait NAME RE`, `tui screen NAME`, `tui stop NAME`.
- **GUI apps** on a private X display: `eval "$(xlab up 1280x800)"` (also routes sound to a null sink), start
  the app, `xlab win PATTERN`, `xlab input -w PATTERN click X Y type text key Return`,
  `xlab shot -w PATTERN --crop WxH+X+Y out.png`, `xlab down`.
- **Android phones and emulators**: `droid devices | sh CMD | shot out.png | ui [REGEX] | tap X Y | tap --text REGEX |
  key BACK | type TEXT | app PKG | start|stop PKG | grant PKG PERM | apk PKG DIR | install APK… [--obb FILE…] |
  log PKG [--fatal] | fps PKG | pair | connect | emu` (`-s SERIAL`, `--user N`). With no device here it runs on
  `$DROID_RELAY`; it stops an adb server it started. Not a hand-typed `adb … shell` line.
- **Web pages**: `webshot URL out.png [--size WxH] [--full] [--mobile] [--dark] [--wait MS]
[--wait-for CSS] [--click CSS] [--type CSS TEXT] [--timeout S]`,
  `webshot URL --eval 'JS'`; always reports status, console errors and page exceptions.
- **Lint and test a repo**: `check [--fix] [--only lint|test]` finds the toolchains (Rust, Python, JS, shell,
  C/C++, Lua, workflows) and runs their format, lint and test steps: one `ok`/`FAIL`/`skip` line each, failure
  tails shown. Not a hand-chained `fmt && clippy && test | tail`.
- **Disk space**: `reclaim [PATH]` ranks regenerable space (build dirs, venvs, caches, trash, old downloads)
  with the command that frees each; it never deletes.
- **After a freeze or crash**: `postmortem [-b N]`; sudo adds root-only logs.
- **Bot pull requests**: `gh-dependabot [--owner OWNER | REPO…] [--merge]` lists Dependabot/Renovate PRs with
  check state; `--merge` merges only the green, mergeable ones (only when the user asked for merging).
- **GitHub vs Codeberg mirrors**: `forge-diff [--owner OWNER | REPO…] --tea-login NAME` reports missing repos,
  stale branches, tags, visibility, description and topic differences.
- **Claude usage limits**: `claude-usage [--json] [--fail-above N] [--watch SECS]` prints the 5-hour and weekly
  windows (percent used, reset time). Run it before starting many agents or a long job, and pace work against it;
  `--fail-above 80` exits 1 when a window is nearly used (exit 2 login expired, 3 network, 4 rate limited). The
  endpoint rate-limits: call it rarely, and `--watch` never polls faster than every 300 s.
- **JSON**: `jshape FILE` (or stdin) for the structure, then `jq` (`gh … --jq`) for the values; `jshape --paths`
  for greppable `.a.b[3] = v` lines. Never `python3 -c 'import json…'` to pick a field.
- **Markdown files**: after writing or editing a `.md` file, run `mdfmt FILE…` (in place; `--check` only lists
  files that need it). It lays tables out the JetBrains way (padded columns, a dash row across each cell) and puts
  one blank line around headings, tables, lists, quotes and code. It never wraps or joins paragraph lines. Claude
  Code runs it by hook.
- **Notebooks**: `nbdump NB.ipynb [CELLS] [--errors]`.
- **Images**: `magick in.png -crop WxH+X+Y +repage -scale 200% out.png`; side by side
  `montage a.png b.png -tile 2x -geometry +4+4 out.png`; difference `magick compare -metric AE a.png b.png null:`.
- **Minified or huge one-line files**: `grep -oP '.{0,200}\Qneedle\E.{0,400}' FILE`.
- **Killing by pattern**: `pkill -f '[s]erver.py'` (bracket one letter); a bare pattern matches the shell
  running the command and kills it too, and so does a bracketed one when the same words stand elsewhere in
  the call: kill in a call of its own.
