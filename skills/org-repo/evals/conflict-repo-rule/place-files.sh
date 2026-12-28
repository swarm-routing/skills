#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
# Builds the fixture in the current directory: a repository in sync with
# today's templates, then the org-rules section of AGENTS.md without its
# markers and with a rule of the repository's own among the org's.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
sync=$here/../../scripts/org-sync
git init -q -b main . && git config user.email eval@example.org && git config user.name eval
# org-sync reads the name from the remote, else from the directory, which a grader may rename
git remote add origin https://github.com/swarm-routing/pheromap
cp -R "$here/files/base/." .
printf '\n<!-- org-sync:begin develop -->\n<!-- org-sync:end develop -->\n' >> README.md
"$sync" init . --kind python --dual '' >/dev/null
"$sync" check . >/dev/null  # the repository starts in sync with today's templates
python3 - <<'EOF'
rule = """9. **Pheromone tables are read, never written.** `tools/pheromap.py` opens a
   run directory read-only.
"""
text = open("AGENTS.md").read()
for marker in ("<!-- org-sync:begin org-rules -->\n", "<!-- org-sync:end org-rules -->\n"):
    assert text.count(marker) == 1
    text = text.replace(marker, "")
assert text.count("\n9. **") == 1
open("AGENTS.md", "w").write(text.replace("\n9. **", "\n" + rule + "10. **"))
EOF
git add -A && git commit -qm base
git update-ref refs/remotes/origin/main HEAD
