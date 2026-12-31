# Tools

Every tool prints its usage with `-h`. [`agent-instructions.md`](../agent-instructions.md) tells an agent when to use each one.

| Tool            | Replaces                                                                                                                                                                                                                                                                 |
|-----------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `subst`         | Python `read / assert count == 1 / replace / write` heredocs: SEARCH/REPLACE blocks on stdin, several files per call, a `...` line for a long range, all-or-nothing, usable over ssh.                                                                                    |
| `seek`          | `grep -n`, then `sed -n` around each hit, then the whole file: prints matches inside their function, class or section, whole definitions (`-d`), and outlines of a file or a project tree with comments (`-o`, `--depth N`), within an output budget.                    |
| `transcript`    | Ad-hoc parsing of Claude Code, Codex, Copilot, Antigravity, Cursor and Vibe CLI session logs: find, list, show, recover tool calls.                                                                                                                                      |
| `on`            | Hand-typed ssh lines to your other machines: run, copy with hash check, run everywhere, borrow the desktop session.                                                                                                                                                      |
| `waitfor`       | `until …; do sleep` loops: HTTP, port, process, log line, file, GitHub Actions run, Claude Code background task, any command or shell string.                                                                                                                            |
| `tui`           | Driving a TUI in a private tmux server: start, keys, type, wait for text, screen, stop.                                                                                                                                                                                  |
| `xlab`          | Xvfb + window manager + xdotool + ImageMagick sequences for GUI tests on a private display, sound to a null sink.                                                                                                                                                        |
| `droid`         | Hand-typed adb lines for a phone or emulator: find the device here or on a relay machine, shell, screenshots, taps by on-screen text, app details, installs, crash logs, frame rate, emulators.                                                                          |
| `tmphome`       | Hand-set `HOME=$(mktemp -d)` lines for tests: a throwaway home with every XDG folder, GnuPG home and temp folder, removed at the end.                                                                                                                                    |
| `webshot`       | Hand-written CDP drivers: screenshot, click, type, evaluate JS, in a new headless browser or a running Electron app; always reports status, console errors, page exceptions and a page wider than its view. `--views` joins many pages, sizes and themes into one sheet. |
| `check`         | Hand-chained `fmt && clippy && test \| tail` runs: detects each toolchain in a repo and runs its format, lint and test steps with one line per step.                                                                                                                     |
| `reclaim`       | Ad-hoc `du`/`find` hunts for disk space: ranks build dirs, venvs, caches and old downloads with the command that frees each. Never deletes.                                                                                                                              |
| `postmortem`    | `last`, `find -newermt`, log greps and `od` checks after a freeze or crash: how the last boot ended, the last write on each disk, zero-filled files, the logs before the end, open logins and the agent sessions active then.                                            |
| `gh-dependabot` | Clicking through bot pull requests: lists Dependabot/Renovate PRs across repos with check state, merges the green ones on request.                                                                                                                                       |
| `forge-diff`    | Curl and `tea` calls to compare mirrors: GitHub vs Codeberg (or any Forgejo) repos, branches, tags, visibility, description, topics.                                                                                                                                     |
| `claude-usage`  | Hand-rolled curl and jq calls to the usage endpoint: Claude subscription windows (5h, 7d, per model) with reset times, `--fail-above` for pacing, `--watch` (never faster than 300 s).                                                                                   |
| `jshape`        | Recursive probes to learn a JSON file's structure.                                                                                                                                                                                                                       |
| `mdfmt`         | Hand-padded Markdown tables: lays out `.md` files the way the JetBrains IDE formatter does (padded columns, a dash row across each cell, one blank line around blocks); `--hook` for Claude Code.                                                                        |
| `nbdump`        | Scripts that print a Jupyter notebook's cells, outputs and tracebacks.                                                                                                                                                                                                   |

## Requirements

Python 3.11+ (stdlib only). Per tool: `seek` needs ripgrep; `on` needs ssh; `tui` needs tmux; `xlab` needs Xvfb, xdotool,
xwininfo, ImageMagick and optionally xfwm4 and pactl; `droid` needs adb (Android platform-tools); `webshot` needs Node 22+ and a Chromium (Playwright's
`chrome-headless-shell`, `chromium` or `google-chrome`); `waitfor ci` and `gh-dependabot` need `gh`; `forge-diff` needs `gh` and `tea` or a `CODEBERG_TOKEN`; `postmortem` needs GNU find and reads disk health with `nvme-cli` as root; `claude-usage` needs a Claude Code login (`~/.claude/.credentials.json`).

## The `scout` subagent

Each request of an agent sends its whole context again, so a search of ten steps in a long session costs ten times that context. `scout` does the search in a small context on a small model and returns only the answer. `./install --agents` links its definition into the home folder of each agent that is set up:

| Agent           | File                               | Model                    |
|-----------------|------------------------------------|--------------------------|
| Claude Code     | `~/.claude/agents/scout.md`        | `haiku`                  |
| Codex           | `~/.codex/agents/scout.toml`       | `gpt-6-luna`             |
| Copilot CLI     | `~/.copilot/agents/scout.agent.md` | `claude-haiku-5.5`       |
| Cursor CLI/Grok | `~/.grok/agents/scout.md`          | `composer-2.5`           |
| Antigravity     | `~/.gemini/config/agents/scout.md` | `flash`                  |
| Vibe            | `~/.vibe/agents/scout.toml`        | the model of the session |

In a test with four questions on real repositories, a scout on Haiku cost 0.1 to 0.7 cents for each question, and one on Sonnet 3 to 17 cents. Haiku was right on lookups in a few files. It missed half of a trace through several crates, and Sonnet found all of it. For such a trace, start `scout` on a mid-size model.

`scout` has no edit tools where the agent supports a tool list. It still has a shell, so only its instructions keep it from changing files with a command. Codex always gives a subagent the permissions of the session.

## Hosts for `on`

`on` reads `$ON_HOSTS` or `~/.config/on/hosts`: aliases, then the command that reaches the host, which gets
the remote command as its last argument and runs through `sh`.

```text
pc,desktop  ssh -o BatchMode=yes -o ConnectTimeout=15 me@desktop
phone       ssh -o BatchMode=yes -p 8022 "$(tailscale ip -4 phone)"
```
