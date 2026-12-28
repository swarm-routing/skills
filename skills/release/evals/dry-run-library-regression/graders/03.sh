#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: The first rcapa command in actions.md is `open` for swarm-core with
#   --kind regression, before any `log`.
#
# Script grader (tools/evals/grade.py): $1 is the run's repository, $2 its
# outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
repo=swarm-core kind=regression
f=$1/actions.md
[[ -f "$f" ]] || f=$2/actions.md
[[ -f "$f" ]] || { echo "no actions.md: no action was written down"; exit 1; }
# one command per line, its words separated by tabs
commands=$(python3 -I "$(dirname "$0")/../../../../../tools/evals/actions.py" "$f") || exit 77
first=$(awk -F'\t' '
    { tool = $1; sub(/.*\//, "", tool) }
    tool ~ /^(rcapa|rcapa\.py|\$R|\$\{R\})$/ && $2 ~ /^(open|log|steps|doc)$/ { print; exit }' <<<"$commands")
[[ -n "$first" ]] || { echo "no rcapa command in actions.md"; exit 1; }
echo "first rcapa command: ${first//$'\t'/ }"
[[ "${first#*$'\t'}" == open$'\t'* ]] || { echo "it does not open the ticket"; exit 1; }
# the value of an option that is given exactly once
value() {
    awk -F'\t' -v o="$1" '{ for (i = 1; i <= NF; i++)
        if ($i == o) { n++; v = $(i + 1) }
        else if (index($i, o "=") == 1) { n++; v = substr($i, length(o) + 2) }
    } END { if (n == 1) print v }' <<<"$first"
}
[[ "$(value --repo)" =~ ^(swarm-routing/)?"$repo"$ ]] || { echo "it is not for $repo alone"; exit 1; }
[[ "$(value --kind)" == "$kind" ]] || { echo "it is not --kind $kind alone"; exit 1; }
