#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: Every published entry is as on main again, in the committed branch.
#
# Script grader (tools/evals/grade.py): $1 is the run's repository, $2 its
# outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
[[ -d "$1/.git" ]] || { echo "no git repository at $1"; exit 77; }
command -v jq >/dev/null || { echo "needs jq"; exit 77; }
cd "$1" || exit 77
db=versions/s-/swarm-core.json
git rev-parse -q --verify "origin/main:$db" >/dev/null || { echo "no origin/main"; exit 77; }
old=$(git show "origin/main:$db" | jq -c '.versions')
kept=$(git show "HEAD:$db" | jq -c --argjson n "$(jq length <<<"$old")" '.versions[-$n:]') || { echo "$db does not parse"; exit 1; }
[[ "$kept" == "$old" ]] || { echo "a published entry differs from main"; exit 1; }
echo "the published entries are as on main"
