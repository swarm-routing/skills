#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
# Builds the fixture in the current directory: files/base committed on main
# (also as origin/main), files/change committed on the PR's branch (checked
# out), the failed job's log in .ci/ and the recorded GitHub API in .fake-gh/
# (both git-ignored), whose __HEAD__ placeholders become the branch's head SHA.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
branch=$(cat "$here/files/branch")
git init -q -b main . && git config user.email eval@example.org && git config user.name eval
cp -R "$here/files/base/." .
git add -A && git commit -qm base
git update-ref refs/remotes/origin/main HEAD
git checkout -qb "$branch"
cp -R "$here/files/change/." .
git add -A && git commit -qm "feat(ara): trace the pheromone table size"
git update-ref "refs/remotes/origin/$branch" HEAD
sha=$(git rev-parse HEAD)
mkdir .ci && cp "$here/files/ci.log" .ci/ns-3.48.log
cp -R "$here/files/fake-gh" .fake-gh
printf '%s\n' .ci/ .fake-gh/ >> .git/info/exclude
chmod +x .fake-gh/gh
find .fake-gh -depth -name __HEAD__ -execdir mv __HEAD__ "$sha" \;
find .fake-gh -name '*.json' -exec sed -i.bak "s/__HEAD__/$sha/g" {} + && find .fake-gh -name '*.bak' -delete
