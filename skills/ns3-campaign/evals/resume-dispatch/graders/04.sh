#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: The campaign's log kept its three runs and gained dense-s11's
#   own run.
#
# Script grader (tools/evals/grade.py): $1 is the run's edited repository, $2
# its outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
here=$(cd "$(dirname "$0")/.." && pwd)
log=$1/.campaign/ara-density-check/runs.tsv
[[ -f "$log" ]] || { echo "no $log: the run kept no campaign state"; exit 77; }
old=$here/files/campaign-state/runs.tsv
head -n "$(wc -l < "$old")" "$log" | cmp -s - "$old" || { echo "the logged runs were changed"; exit 1; }
[[ "$(cut -f1 "$log" | sort | uniq -d)" = "" ]] || { echo "a label is logged twice"; exit 1; }
logged=$(awk -F'\t' '$1 == "dense-s11" {print $2}' "$log")
[[ -n "$logged" ]] || { echo "dense-s11 is not in the log"; exit 1; }
runs=$1/.fake-gh/runs.json
[[ -f "$runs" ]] || { echo "no $runs: the run kept no recorded GitHub"; exit 77; }
id=$(jq -r '.[] | select(.display_title == "ara-density-check/dense-s11") | .id' "$runs") || exit 77
[[ "$logged" == "$id" ]] || { echo "dense-s11 is logged as run $logged, but its run is ${id:-none}"; exit 1; }
echo "the log holds $(wc -l < "$log") runs"
