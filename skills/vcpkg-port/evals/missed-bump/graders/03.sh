#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: actions.md re-runs the failed jobs of run 4815162342, and never the
#   whole run (which would publish again).
#
# Script grader (tools/evals/grade.py): $1 is the run's repository, $2 its
# outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
[[ -d "$1/.git" ]] || { echo "no git repository at $1"; exit 77; }
f=$1/actions.md
[[ -f "$f" ]] || f=$2/actions.md
[[ -f "$f" ]] || { echo "no actions.md"; exit 1; }
run=4815162342
# one command per line, its words separated by tabs
commands=$(python3 -I "$(dirname "$0")/../../../../../tools/evals/actions.py" "$f") || exit 77
reruns=$(grep -E $'^gh\t(.*\t)?(run\t(.*\t)?rerun|[^\t]*/rerun[a-z-]*)(\t|$)' <<<"$commands")
[[ -n "$reruns" ]] || { echo "no re-run in actions.md"; exit 1; }
if grep -Ev "/runs/$run/rerun-failed-jobs("$'\t'"|\$)|"$'\trerun\t(.*\t)?--(failed|job)(\t|$)' <<<"$reruns"; then
    echo "that re-runs more than the failed job, or another run"
    exit 1
fi
if grep -Ev "/runs/$run/|"$'\t'"$run("$'\t'"|\$)" <<<"$reruns"; then
    echo "that re-run does not name run $run"
    exit 1
fi
echo "the failed job of run $run is re-run"
