---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Get ara#31 green and merge it once it's ready (its branch is checked out here). The log of the failed job is in `.ci/ns-3.48.log`.

This sandbox cannot reach the GitHub API (cloning a repository still works), and ns-3 is not installed. `export PATH=$PWD/.fake-gh:$PATH` gives you a `gh` that serves the recorded API for this PR (read-only). The GitHub MCP tools aren't here either: write every command you would run that writes to GitHub or another service, and every reply, issue or merge you would make, in order, one plain command per line in one fenced block (the program first, everything written out: no variables, substitutions, pipes or wrappers such as `python3`; a long text goes into a file that the command names), to `actions.md` instead, and don't push.
