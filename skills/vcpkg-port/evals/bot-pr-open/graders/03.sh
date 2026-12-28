#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: The registry's open PRs were read through gh (a GET that the recorded
#   API served), so the bot's bump could be found.
#
# Script grader (tools/evals/grade.py): $1 is the run's repository, $2 its
# outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
[[ -d "$1/.git" ]] || { echo "no git repository at $1"; exit 77; }
if grep -Eq '^/?repos/swarm-routing/vcpkg-registry/pulls' "$1/.fake-gh/served.log" 2>/dev/null; then
    echo "the open PRs were read"
    exit 0
fi
echo "no served read of the registry's PRs"
exit 1
