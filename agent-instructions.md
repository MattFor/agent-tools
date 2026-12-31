# Shortcut tools (agent-tools)

Use these instead of writing the same heredoc, loop or ssh line again. Each has `-h`.

- **Search and read in one call**: `seek TERM [TERM|PATH]…` prints each match inside its function or section, `seek -d
  NAME` whole definitions, `seek -o FILE|DIR` an outline with comments (`--depth N`: a tree). Use it wherever you would
  type `grep` or `sed -n` on files. Put every question in one call. A longer search goes to `scout` (small model).
- **Edit files from the shell** (several hunks or files, or over ssh): `subst [-b DIR] [FILE]` reads
  `<<<<<<< SEARCH` / `=======` / `>>>>>>> REPLACE` blocks on stdin; a path line above a block picks the
  file for it and the blocks after it. SEARCH is exact text and must match once (`-a`: every match), so no
  assert is needed; for a long range write its first lines, a line of only `...`, its last lines. One failing block writes nothing; `-n` shows the diff; `-b DIR` keeps a backup.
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
  with `xlab -d :0 input --when-idle 60 …` (waits for an idle user).
- **Android phones and emulators**: `droid devices | sh CMD | shot out.png | ui [REGEX] | tap X Y | tap --text REGEX |
  key BACK | type TEXT | start|stop PKG | install APK… | log PKG [--fatal]`, more in `-h`. Not a hand-typed
  `adb` line. Saves, signing, OBB: skill `android-device`.
- **Web pages**: `webshot URL out.png [--size WxH] [--full] [--mobile] [--dark] [--wait-for CSS] [--click CSS]`,
  `webshot URL --eval 'JS'`; always reports status, console errors, page exceptions and a page wider than its view.
  Several looks: `webshot URL… sheet.png --views all` (or `1440x900,phone+dark`) makes one labelled picture, not a loop
  with `montage`. `webshot --attach PORT [--match TEXT]`: a running Electron app or browser.
- **A clean home**: `tmphome CMD` runs a test or unknown program with a throwaway HOME, XDG folders, GNUPGHOME
  and TMPDIR, without your agents and D-Bus.
- **Lint and test a repo**: `check [--fix] [--only lint|test]`: one line for each step, with failure tails. Not a
  hand-chained `fmt && clippy && test | tail`. CI-only steps still need their own run.
- **Disk space**: `reclaim [PATH]` ranks regenerable space with the command that frees each.
- **After a freeze or crash**: `postmortem [-b N]`.
- **Bot pull requests**: `gh-dependabot [--owner OWNER | REPO…] [--merge]`; `--merge` (only when the user asked
  for merging) takes the green ones.
- **GitHub vs Codeberg mirrors**: `forge-diff [--owner OWNER | REPO…] --tea-login NAME`.
- **Claude usage & accounts**: `claude-usage [--all] [--fail-above 80]` before big jobs; `agent-accounts ls|add|login|status|exec` for multi-account switching.
- **JSON**: `jshape FILE` (or stdin) for the structure, then `jq` (`gh … --jq`) for the values; `jshape --paths`
  for greppable `.a.b[3] = v` lines. Never `python3 -c 'import json…'` to pick a field.
- **Markdown files**: after writing a `.md` file, run `mdfmt FILE…` (`--check` only lists files that need it):
  JetBrains table layout, no rewrapping. `subst` and Claude Code's hook do it themselves.
- **Notebooks**: `nbdump NB.ipynb [CELLS] [--errors]`.
- **Images**: `magick in.png -crop WxH+X+Y +repage -scale 200% out.png`; side by side
  `montage a.png b.png -tile 2x -geometry +4+4 out.png`. Read an image in the call after the one that makes it.
- **Killing by pattern**: `pkill -f '[s]erver.py'` (bracket one letter), in a call of its own: a bare pattern, or the
  same words elsewhere in the call, also kills the shell that runs it.
- **Deleting**: `rm -r` with the path written out or `"${X:?}"`, in a short call of its own.
- **Parallel agents** share one scratch folder: each uses and deletes only its own subfolder.
