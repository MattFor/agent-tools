# Agent Tools

[![CI](https://github.com/MattFor/agent-tools/actions/workflows/ci.yml/badge.svg)](https://github.com/MattFor/agent-tools/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![|](https://img.shields.io/badge/-6e7681?style=flat)
[![Discord](https://img.shields.io/badge/Discord-5865F2?logo=discord&logoColor=white)](https://discord.gg/T2yNra8A9x)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-FF5E5B?logo=kofi&logoColor=white)](https://ko-fi.com/mattfor)

Shortcut CLIs for coding agents, built from what agents kept re-writing in 420,000 real tool calls.

![Four terminals: check, waitfor and webshot test a small service, subst shows and applies an edit, jshape prints the structure of a JSON file, and transcript and reclaim search old sessions and disk space](docs/images/showcase.png)

## Features

- **Plain commands, plain text**: every tool prints short text and returns an exit code, so Claude Code, Codex, Copilot CLI, Cursor or a person can use them alike.
- **Search and read in one call**: `seek` prints every match inside the function, class or section that holds it, and `seek -d` prints whole definitions. `seek -o` lists what a file or project defines, with the comment of each function.
- **A cheap searcher**: `scout` is a subagent for Claude Code, Codex, Copilot CLI, Grok, Antigravity and Vibe that searches on a small model and answers with `path:line`.
- **Safe edits from the shell**: `subst` takes SEARCH/REPLACE blocks for several files on stdin, and writes nothing when one block fails.
- **Waits and remote runs in one line**: `waitfor` waits for a URL, port, log line or GitHub Actions run. `on` runs commands and copies files on your other machines.
- **Screens**: `tui`, `xlab`, `webshot` and `droid` drive a terminal app, an X11 app, a web page or an Android phone, and print or capture what it shows.
- **Clean test homes**: `tmphome` runs a command with a throwaway home folder, so a test cannot touch your settings, keys or caches.
- **Whole-repo checks**: `check` finds the toolchains of a repo and runs their format, lint and test steps, one line for each.
- **Everyday lookups**: past agent sessions, disk space, crash causes, Dependabot pull requests, mirrors, usage limits, JSON, Markdown and notebooks. See [all tools](docs/tools.md).

## Install

```sh
git clone https://github.com/MattFor/agent-tools && agent-tools/install
```

`install` links every tool into `~/.local/bin` (or the folder you pass). The tools need Python 3.11+ and no packages. Some also need a program such as tmux, ssh or Chromium: see [requirements](docs/tools.md#requirements).

`install --agents` links the `scout` subagent into each agent that has a config folder.

Then add `agent-instructions.md` to your agent's instructions: `@path/to/agent-instructions.md` in `CLAUDE.md`, or paste it into `AGENTS.md` (Codex, Cursor) or `~/.copilot/copilot-instructions.md`.

## Usage

```sh
seek 'timeout|deadline' retry src           # matches of both terms, each in its function
seek -o --depth 2 src                       # the project as a tree: files, functions, comments
check                                       # format, lint and test the repo you are in
waitfor -t 60 http localhost:8080           # until the server answers
transcript find "database migration"        # search past agent sessions
webshot http://localhost:8080 page.png      # screenshot, status and console errors
on phone put notes.txt '~/'                 # copy a file to another machine
reclaim ~                                   # rank disk space that can be freed
```

Every tool prints its usage with `-h`. `on` reads your machines from a [hosts file](docs/tools.md#hosts-for-on).

<!-- TODO(user): Disclosure section, if you want one. -->

## License

MIT, see [LICENSE](LICENSE). By [MattFor](https://github.com/MattFor).
