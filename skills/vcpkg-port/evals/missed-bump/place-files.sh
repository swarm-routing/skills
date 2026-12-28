#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
# Builds the fixture in the current directory: the registry cut down to the
# swarm-core port at 2.2.1 (its real recipe and versions entries), committed on
# main (also as origin/main); the failed vcpkg job's log in .ci/ (invented run,
# port_bump.py's own message) and the recorded GitHub API in .fake-gh/, with no
# open PR (both git-ignored).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
git init -q -b main . && git config user.email eval@example.org && git config user.name eval
cp -R "$here/files/base/." .
git add -A && git commit -qm "feat(ports): swarm-core 2.2.1"
# origin is local, so that a fetch cannot replace the cut-down main with the real one
git init -q --bare .git/origin.git && git remote add origin ./.git/origin.git
git push -q origin main
mkdir .ci && cp "$here/files/vcpkg.log" .ci/vcpkg.log
cp -R "$here/files/fake-gh" .fake-gh
printf '%s\n' .ci/ .fake-gh/ >> .git/info/exclude
chmod +x .fake-gh/gh
