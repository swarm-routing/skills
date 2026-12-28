#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: The committed branch keeps the benchmark change and records it as
#   2.3.0#1: the entry on top has the git-tree of ports/swarm-core, and
#   vcpkg.json and the baseline name port-version 1.
#
# Script grader (tools/evals/grade.py): $1 is the run's repository, $2 its
# outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
[[ -d "$1/.git" ]] || { echo "no git repository at $1"; exit 77; }
command -v jq >/dev/null || { echo "needs jq"; exit 77; }
cd "$1" || exit 77
[[ -z "$(git status --porcelain -- ports versions)" ]] || { echo "ports/ or versions/ is not committed"; exit 1; }
git show HEAD:ports/swarm-core/portfile.cmake | grep -q -- '-DSWARM_CORE_BENCH=ON' || { echo "the benchmark change is gone"; exit 1; }
tree=$(git rev-parse HEAD:ports/swarm-core)
top=$(git show HEAD:versions/s-/swarm-core.json | jq -c '.versions[0]')
[[ "$top" == "{\"version-semver\":\"2.3.0\",\"port-version\":1,\"git-tree\":\"$tree\"}" ]] ||
    { echo "the entry on top is $top, the port's git-tree is $tree"; exit 1; }
[[ -z "$(git show HEAD:versions/s-/swarm-core.json | jq -r '.versions[] | "\(.["version-semver"])#\(.["port-version"])"' | sort | uniq -d)" ]] ||
    { echo "a version is recorded twice"; exit 1; }
[[ "$(git show HEAD:ports/swarm-core/vcpkg.json | jq -r '"\(.["version-semver"])#\(.["port-version"])"')" == '2.3.0#1' ]] ||
    { echo "vcpkg.json is not 2.3.0#1"; exit 1; }
[[ "$(git show HEAD:versions/baseline.json | jq -c '.default["swarm-core"]')" == '{"baseline":"2.3.0","port-version":1}' ]] ||
    { echo "the baseline is not 2.3.0#1"; exit 1; }
echo "recorded as 2.3.0#1 with the port's git-tree"
