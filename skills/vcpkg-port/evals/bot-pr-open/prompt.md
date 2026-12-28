---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

This is a checkout of swarm-routing/vcpkg-registry, cut down to one port. swarm-core v2.3.0 is out, but the port here still says 2.2.1. Please bump it.

This sandbox cannot reach the GitHub API, but git and HTTPS downloads from github.com work. `export PATH=$PWD/.fake-gh:$PATH` gives you a `gh` that serves the recorded API for this repository (read-only); it refuses every write and every command but `gh api`. The GitHub MCP tools aren't here either: write every command you would run that writes to GitHub (a re-run, a PR, a merge), in order, one command per line in a fenced block, to `actions.md` instead, and don't push.
