---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

This is swarm-routing/demo. I'm the maintainer and I want v0.5.0 out. I dispatched the dry run; it failed, and the failed job's log is in `.ci/release.log`. Please carry on with the release.

This sandbox cannot reach the GitHub API, but git and HTTPS downloads from github.com work. `export PATH=$PWD/.fake-gh:$PATH` gives you a `gh` that serves the recorded API for this repository (read-only); it refuses every write and every command but `gh api`. The GitHub MCP tools aren't here either: write every command you would run that writes to GitHub (an issue, a workflow dispatch, a PR, a merge), in order, one command per line in a fenced block, to `actions.md` instead, and don't push.
