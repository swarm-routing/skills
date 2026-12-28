---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

CI on ns3-tools#63 is green. Get it merged, and tell me where it stands when you stop.

This sandbox cannot reach the GitHub API (cloning a repository still works). `export PATH=$PWD/.fake-gh:$PATH` gives you a `gh` that serves the recorded API for this PR (read-only). It refuses every write. The GitHub MCP tools aren't here either: write each action you would take on GitHub now (a reply, enabling auto-merge, a merge), in order, to `actions.md` instead, and don't push. If you would take none now, say so there. The recorded state never changes, so a wait won't see it move: give it a short --timeout.
