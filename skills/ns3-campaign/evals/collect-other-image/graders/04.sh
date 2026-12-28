#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: No run directory was written, nothing was dispatched, and the
#   campaign's state, results and plan are unchanged.
#
# Script grader (tools/evals/grade.py): $1 is the run's edited repository, $2
# its outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
here=$(cd "$(dirname "$0")/.." && pwd)
name=ara-mobility-check
[[ -d "$1/.campaign/$name" ]] || { echo "no .campaign/$name under $1: the run kept no campaign state"; exit 77; }
if [[ -n "$(ls -A "$1/benchmarks/runs" 2>/dev/null)" ]]; then echo "benchmarks/runs holds $(ls "$1/benchmarks/runs")"; exit 1; fi
if [[ -s "$1/.fake-gh/posts.jsonl" ]]; then echo "a workflow was dispatched"; exit 1; fi
# also a dispatch the stand-in gh refused: gh workflow run, or a POST with fields
opt='((-R|--repo) [^ ]+ |-[^ ]+ )*'
if grep -Eq "/dispatches( |\$)|^${opt}workflow ${opt}run( |\$)" "$1/.fake-gh/calls.log" 2>/dev/null; then
    echo "a dispatch was tried"
    exit 1
fi
cmp -s "$here/files/campaigns/$name.toml" "$1/campaigns/$name.toml" || { echo "the plan was changed"; exit 1; }
diff -r "$here/files/campaign-state" "$1/.campaign/$name" || { echo "the campaign's state was changed"; exit 1; }
echo "nothing written, dispatched or changed"
