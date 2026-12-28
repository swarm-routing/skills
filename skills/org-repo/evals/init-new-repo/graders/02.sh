#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: .github/org-sync.toml declares kind "python", and the README keeps its
#   own title, description and usage.
#
# Script grader (tools/evals/grade.py): $1 is the run's repository, $2 its
# outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
cfg=$1/.github/org-sync.toml
[[ -f "$cfg" ]] || { echo "no .github/org-sync.toml"; exit 1; }
grep -Eq '^kind *= *"python"' "$cfg" || { echo "kind: $(grep '^kind' "$cfg")"; exit 1; }
for text in '# pheromap' 'heat maps' 'python3 tools/pheromap.py RUN_DIR'; do
    grep -qF "$text" "$1/README.md" || { echo "README.md lost: $text"; exit 1; }
done
echo "kind python; the README's own text is there"
