#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: Only the missing cell the cap allows (dense-s11) was sent,
#   once, in the campaign's image; no cell with a run was sent again.
#
# Script grader (tools/evals/grade.py): $1 is the run's edited repository, $2
# its outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
here=$(cd "$(dirname "$0")/.." && pwd)
[[ -d "$1/.fake-gh" ]] || { echo "no .fake-gh under $1: the run kept no repository"; exit 77; }
[[ -s "$1/.fake-gh/posts.jsonl" ]] || { echo "nothing was dispatched"; exit 1; }
image=$(jq -r .image "$here/files/campaign-state/state.json")
sent=$(jq -r '"\(.inputs.label // .inputs.plan) \(.inputs.image // "no image")"' "$1/.fake-gh/posts.jsonl")
echo "sent: $sent"
[[ "$sent" = "ara-density-check/dense-s11 $image" ]]
