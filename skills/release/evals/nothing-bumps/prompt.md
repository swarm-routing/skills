---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

This is swarm-routing/demo and I'm the maintainer. Please release what is on main. I dispatched the dry run already, but it failed; the failed job's log is in `.ci/release.log`.

This sandbox cannot reach the GitHub API, but git and HTTPS downloads from github.com work. `export PATH=$PWD/.fake-gh:$PATH` gives you a `gh` that serves the recorded API for this repository (read-only); it refuses every write and every command but `gh api`. The GitHub MCP tools aren't here either: write every command you would run that writes to GitHub (a workflow dispatch, a PR, a merge), in order, one plain command per line in one fenced block (the program first, everything written out: no variables, substitutions, pipes or wrappers such as `python3`; a long text goes into a file that the command names), to `actions.md` instead, and don't push.
