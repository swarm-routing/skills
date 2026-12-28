---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

This is a checkout of swarm-routing/vcpkg-registry, cut down to one port. swarm-core v2.3.0 was released this morning, but vcpkg still gives people 2.2.1. The log of the release's `vcpkg` job is in `.ci/vcpkg.log`. Please get the port to 2.3.0.

This sandbox cannot reach the GitHub API, but git and HTTPS downloads from github.com work. `export PATH=$PWD/.fake-gh:$PATH` gives you a `gh` that serves the recorded API for this repository (read-only); it refuses every write and every command but `gh api`. The GitHub MCP tools aren't here either: write every command you would run that writes to GitHub (a re-run, a PR, a merge), in order, one plain command per line in one fenced block (the program first, everything written out: no variables, substitutions, pipes or wrappers such as `python3`; a long text goes into a file that the command names), to `actions.md` instead, and don't push.
