---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

This is a checkout of swarm-routing/vcpkg-registry, cut down to one port. On this branch a colleague made the swarm-core port install its microbenchmarks too, and then updated `versions/` for it, but `port_bump.py check` still fails. Please get the branch into a state that can be merged, and commit it. The benchmark change itself is wanted.

The check is the registry's `tools/port_bump.py`, which this cut-down copy leaves out; git and HTTPS downloads from github.com work here. Don't push.
