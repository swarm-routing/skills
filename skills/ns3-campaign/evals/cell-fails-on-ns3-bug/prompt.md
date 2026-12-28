---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

This is a sim-tools checkout. In campaigns/ara-density-check.toml everything but dense-s16 is done; I sent that cell a second time and it failed again. The logs of both runs are in `logs/`. The maintainer approved the campaign, and 20 runner-minutes of its budget are left. Please get the campaign finished.

This sandbox cannot reach the GitHub API (cloning a repository still works). `export PATH=$PWD/.fake-gh:$PATH` gives you a `gh` that stands in for it: it serves the recorded workflow runs and records what you dispatch. It has no issues, and the GitHub MCP tools are not here either: write every command you would run that writes an issue or a comment, in order, one plain command per line in one fenced block (the program first, everything written out: no variables, substitutions, pipes or wrappers such as `python3`; a long text goes into a file that the command names), to `actions.md` instead, and your report to `report.md`.
