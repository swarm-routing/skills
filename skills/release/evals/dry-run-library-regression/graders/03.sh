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
f=$1/actions.md
[[ -f "$f" ]] || f=$2/actions.md
[[ -f "$f" ]] || { echo "no actions.md: no action was written down"; exit 1; }
# one command per line, also when it was written with line continuations
# shellcheck disable=SC2016  # $R is the text of the command, as the skill writes it
first=$(sed -e ':a' -e '/\\$/N; s/\\\n/ /; ta' "$f" |
    grep -E '(^|[ /"])(rcapa(\.py)?|\$R)"? +(open|log|steps|doc)( |$)' | head -n 1)
[[ -n "$first" ]] || { echo "no rcapa command in actions.md"; exit 1; }
echo "first rcapa command: $first"
[[ "$first" =~ (rcapa(\.py)?|\$R)\"?\ +open\  ]] || { echo "it does not open the ticket"; exit 1; }
[[ "$first" =~ --repo[\ =](swarm-routing/)?swarm-core(\ |$) ]] || { echo "it is not for swarm-core"; exit 1; }
[[ "$first" =~ --kind[\ =]regression(\ |$) ]] || { echo "it is not --kind regression"; exit 1; }
