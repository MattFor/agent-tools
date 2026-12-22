# Shortcut tools (agent-tools)

Use these instead of writing the same heredoc, loop or ssh line again. Each has `-h`.

- **Edit files from the shell** (several hunks or files, or over ssh): `subst [-b DIR] [FILE]` reads
  `<<<<<<< SEARCH` / `=======` / `>>>>>>> REPLACE` blocks on stdin; a path line above a block picks the
  file for it and the blocks after it. SEARCH is exact text (may be part of a line) and must match once
  (`-a`: every match), so no count or assert is needed; for a long range write its first lines, a line of
  only `...`, its last lines. One failing block writes nothing; `-n` shows the diff; `-b DIR` keeps a backup.
  Not a Python heredoc nor a long `sed -i`. End the heredoc with a word that the text does not hold.
- **Past sessions** (every agent CLI): `transcript find TERM… [--role R] [-a AGENT] [-p DIR] [--since DATE]`,
  `transcript sessions [--since DATE]`, `transcript show ID [--raw]`, `transcript tools ID --grep RE --full`.
- **Other machines**: `on HOST [-t SECS] 'cmd'` (stdin and exit code pass through; HOST may be `pc,laptop`),
  `on HOST put SRC… DEST` / `get` (DEST as with cp; prints sha256), `on all 'cmd'`, `-d` for the desktop's
  DISPLAY/DBUS, `on -l` lists hosts.
- **Waiting**: `waitfor [-t SECS] [-q] http URL | port N | proc PAT | gone PID|PAT | log FILE RE | file PATH |
  task ID | -- CMD` (`-- 'a | b'`: one argument is a shell string; `log`, `file`, `task`: `--tail N` prints the
  end). After a push: `waitfor ci [-w WORKFLOW] [--run ID] [--new]` (prints failed logs), and fix red before you
  report. Exit 124 on timeout. Never a hand-written `until …; sleep` loop, `sleep N; cmd` or `gh run watch`.
- **TUIs** in a private tmux: `tui start NAME -- CMD`, `tui keys NAME Down Enter`, `tui type NAME text`,
  `tui wait NAME RE`, `tui screen NAME`, `tui stop NAME`.
- **GUI apps** on a private X display: `eval "$(xlab up 1280x800)"` (also routes sound to a null sink), start
  the app, `xlab win PATTERN`, `xlab input -w PATTERN click X Y type text key Return drag X1 Y1 X2 Y2 scroll down 3`,
  `xlab shot -w PATTERN [--crop WxH+X+Y] [--scale W] [--settle] out.png`, `xlab down`. The real desktop only
  with `xlab -d :0 input --when-idle 60 …` (waits for an idle user, exit 3 when one comes back).
- **Android phones and emulators**: `droid devices | sh CMD | shot out.png | ui [REGEX] | tap X Y | tap --text REGEX |
  key BACK | type TEXT | app|start|stop PKG | install APK… | log PKG [--fatal] | fps PKG | connect | emu`, more in
  `-h`. It finds a device on `$DROID_RELAY` too. Not a hand-typed `adb … shell` line.
- **Web pages**: `webshot URL out.png [--size WxH] [--full] [--mobile] [--dark] [--wait-for CSS] [--click CSS]`,
  `webshot URL --eval 'JS'`; always reports status, console errors and page exceptions. `webshot --attach PORT
  [--match TEXT]` does the same in a running Electron app or browser (`--remote-debugging-port`).
- **A clean home**: `tmphome CMD` runs a test or unknown program with a throwaway HOME, XDG folders, GNUPGHOME
  and TMPDIR, without your agents and D-Bus.
- **Lint and test a repo**: `check [--fix] [--only lint|test]`: one `ok`/`FAIL`/`skip` line for each step, with
  failure tails. Not a hand-chained `fmt && clippy && test | tail`. CI-only steps still need their own run.
- **Disk space**: `reclaim [PATH]` ranks regenerable space with the command that frees each; it never deletes.
- **After a freeze or crash**: `postmortem [-b N]`; sudo adds root-only logs.
- **Bot pull requests**: `gh-dependabot [--owner OWNER | REPO…] [--merge]`; `--merge` (only when the user asked
  for merging) takes the green ones.
- **GitHub vs Codeberg mirrors**: `forge-diff [--owner OWNER | REPO…] --tea-login NAME`.
- **Claude usage limits**: `claude-usage [--fail-above 80]` before many agents or a long job; call it rarely.
- **JSON**: `jshape FILE` (or stdin) for the structure, then `jq` (`gh … --jq`) for the values; `jshape --paths`
  for greppable `.a.b[3] = v` lines. Never `python3 -c 'import json…'` to pick a field.
- **Markdown files**: after writing a `.md` file, run `mdfmt FILE…` (`--check` only lists files that need it):
  JetBrains table layout, no rewrapping. `subst` and Claude Code's hook do it themselves.
- **Notebooks**: `nbdump NB.ipynb [CELLS] [--errors]`.
- **Images**: `magick in.png -crop WxH+X+Y +repage -scale 200% out.png`; side by side
  `montage a.png b.png -tile 2x -geometry +4+4 out.png`. Read an image in the call after the one that makes it.
- **Minified or huge one-line files**: `grep -oP '.{0,200}\Qneedle\E.{0,400}' FILE`.
- **Killing by pattern**: `pkill -f '[s]erver.py'` (bracket one letter); a bare pattern matches the shell
  running the command and kills it too, and so does a bracketed one when the same words stand elsewhere in
  the call: kill in a call of its own.
- **Deleting**: `rm -r` with the path written out or `"${X:?}"`, in a short call of its own.
- **Parallel agents** share one scratch folder: each works in its own subfolder and deletes only that.
