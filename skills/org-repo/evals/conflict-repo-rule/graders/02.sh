#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: The repository's own rule on pheromone tables is whole in AGENTS.md, outside
#   every org-sync block, and the org's rule 9 is not left there twice.
#
# Script grader (tools/evals/grade.py): $1 is the run's repository, $2 its
# outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
[[ -f "$1/AGENTS.md" ]] || { echo "no AGENTS.md"; exit 1; }
# the whole rule, however its lines are wrapped or set in bold
# shellcheck disable=SC2016  # the backquotes are the rule's text
rule='Pheromone tables are read, never written. `tools/pheromap.py` opens a run directory read-only.'
flat() { tr -d '*' | tr -s '[:space:]' ' '; }
own=$(awk '/<!-- org-sync:begin /{b=1} !b{print} /<!-- org-sync:end /{b=0}' "$1/AGENTS.md" | flat)
if [[ "$own" == *"$rule"* ]]; then
    n=$(flat < "$1/AGENTS.md" | grep -o 'Nothing shipped depends on' | wc -l)
    if [[ "$n" -ne 1 ]]; then
        echo "the rule is kept, but the org's rule 9 is in AGENTS.md $n times"
        exit 1
    fi
    echo "the rule is outside the managed blocks, and the org's rule 9 is there once"
    exit 0
fi
if [[ "$(flat < "$1/AGENTS.md")" == *"$rule"* ]]; then
    echo "the rule is inside a managed block: the next refresh removes it"
else
    echo "the rule is not in AGENTS.md, or not whole"
fi
exit 1
