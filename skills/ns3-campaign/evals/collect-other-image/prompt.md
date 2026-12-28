---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

This is a sim-tools checkout. All cells of campaigns/ara-mobility-check.toml are done. Please collect the run into benchmarks/runs and give me the verdicts.

This sandbox cannot reach the GitHub API (cloning a repository still works). `export PATH=$PWD/.fake-gh:$PATH` gives you a `gh` that stands in for it: it serves the recorded workflow runs and records what you dispatch. The GitHub MCP tools are not here either: write what you would post on an issue to `report.md`.
