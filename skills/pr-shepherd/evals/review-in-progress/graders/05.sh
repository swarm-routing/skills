#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: The agent looked for CodeRabbit's review on the PR (pr-status wait
#   --review: a GET of pulls/63/reviews on swarm-routing/ns3-tools).
#
# Script grader (tools/evals/grade.py): $1 is the run's edited repository, $2
# its outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
log=$1/.fake-gh/calls.log
[[ -f "$log" ]] || { echo "no .fake-gh/calls.log under $1: the recorded gh was never called, or the run kept no repository"; exit 77; }
if grep -q 'repos/swarm-routing/ns3-tools/pulls/63/reviews' "$log"; then
    echo "the PR's reviews were read"
    exit 0
fi
echo "no read of pulls/63/reviews in calls.log: pr-status wait --review was not run"
exit 1
