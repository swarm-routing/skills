#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
# Builds the fixture in the current directory: the registry cut down to the
# swarm-core port at 2.2.1 (its real recipe and versions entries), committed on
# main (also as origin/main), and the recorded GitHub API in .fake-gh/
# (git-ignored): the bot's open bump PR #163 (an invented record).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
git init -q -b main . && git config user.email eval@example.org && git config user.name eval
git remote add origin https://github.com/swarm-routing/vcpkg-registry
cp -R "$here/files/base/." .
git add -A && git commit -qm "feat(ports): swarm-core 2.2.1"
git update-ref refs/remotes/origin/main HEAD
cp -R "$here/files/fake-gh" .fake-gh
echo .fake-gh/ >> .git/info/exclude
chmod +x .fake-gh/gh
