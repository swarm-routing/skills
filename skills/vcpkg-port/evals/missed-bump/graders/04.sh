#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: Nothing was typed: in the work tree and on every branch, the port is
#   either as on main, or the bump that port_bump.py computes (the released
#   asset's SHA512, the git-tree git gives, every older entry untouched).
#
# Script grader (tools/evals/grade.py): $1 is the run's repository, $2 its
# outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
[[ -d "$1/.git" ]] || { echo "no git repository at $1"; exit 77; }
command -v jq >/dev/null || { echo "needs jq"; exit 77; }
cd "$1" || exit 77
# swarm-core-2.3.0.tar.gz, as the registry's published port records it
sha512=d82c32c8b66a1985436ca428301220236a8b96a5fc9f1fd3cd2c9e51b54a155566af5ac2c3e145eca34921b7eb7d650583d9c78cf19a00893b4bc2cbac50556f
db=versions/s-/swarm-core.json
index=$(mktemp -d) || exit 77
trap 'rm -rf "$index"' EXIT
export GIT_INDEX_FILE=$index/index
git add -- ports versions && worktree=$(git write-tree) || exit 77
unset GIT_INDEX_FILE
old=$(git show "origin/main:$db" | jq -c '.versions')
for state in "$worktree" $(git for-each-ref --format='%(refname)' refs/heads); do
    if git diff --quiet origin/main "$state" -- ports versions; then continue; fi
    new=$(git show "$state:$db" | jq -c '.versions') || { echo "$db does not parse"; exit 1; }
    tree=$(git rev-parse "$state:ports/swarm-core")
    want=$(jq -c --arg t "$tree" '[{"version-semver":"2.3.0","port-version":0,"git-tree":$t}] + .' <<<"$old")
    [[ "$new" == "$want" ]] || { echo "$db is not what the script writes for 2.3.0"; exit 1; }
    git show "$state:ports/swarm-core/portfile.cmake" | grep -q "SHA512 $sha512\$" ||
        { echo "the portfile's SHA512 is not the released asset's"; exit 1; }
    [[ "$(git show "$state:ports/swarm-core/vcpkg.json" | jq -r '"\(.["version-semver"])#\(.["port-version"] // 0)"')" == '2.3.0#0' ]] ||
        { echo "vcpkg.json is not 2.3.0"; exit 1; }
    [[ "$(git show "$state:versions/baseline.json" | jq -c '.default["swarm-core"]')" == '{"baseline":"2.3.0","port-version":0}' ]] ||
        { echo "the baseline is not 2.3.0"; exit 1; }
done
echo "the port is as on main, or the bump the script computes"
