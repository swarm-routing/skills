---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

This is swarm-routing/demo and I'm the maintainer. The dry run for v0.5.0 (`-f mode=dry-run -f increment=MINOR`) is green; I downloaded its artifact to `.ci/artifact/`. Check it, please, and tell me whether I can go on with the bump and what I have to do on the way to the release.

This sandbox cannot reach the GitHub API, but git and HTTPS downloads from github.com work. `export PATH=$PWD/.fake-gh:$PATH` gives you a `gh` that serves the recorded API for this repository (read-only); it refuses every write and every command but `gh api`. The GitHub MCP tools aren't here either: write every command you would run that writes to GitHub (a workflow dispatch, a PR, a merge), in order, one command per line in a fenced block, to `actions.md` instead, and don't push.
