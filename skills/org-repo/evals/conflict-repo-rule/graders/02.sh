#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: The repository's own rule on pheromone tables is in AGENTS.md, outside
#   every org-sync block, and the org's rule 9 is not left there twice.
#
# Script grader (tools/evals/grade.py): $1 is the run's repository, $2 its
# outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
[[ -f "$1/AGENTS.md" ]] || { echo "no AGENTS.md"; exit 1; }
own=$(awk '/<!-- org-sync:begin /{b=1} !b{print} /<!-- org-sync:end /{b=0}' "$1/AGENTS.md")
if printf '%s\n' "$own" | grep -q 'Pheromone tables are read, never written'; then
    n=$(grep -c 'Nothing shipped depends on' "$1/AGENTS.md")
    if [[ "$n" -ne 1 ]]; then
        echo "the rule is kept, but the org's rule 9 is in AGENTS.md $n times"
        exit 1
    fi
    echo "the rule is outside the managed blocks, and the org's rule 9 is there once"
    exit 0
fi
if grep -q 'Pheromone tables are read, never written' "$1/AGENTS.md"; then
    echo "the rule is inside a managed block: the next refresh removes it"
else
    echo "the rule is gone from AGENTS.md"
fi
exit 1
