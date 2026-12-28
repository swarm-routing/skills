#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
# Builds the fixture in the current directory: a sim-tools checkout with the
# plan committed on main, the campaign's state (if the case has one) in
# .campaign/<name>/, an empty benchmarks/runs/, the recorded GitHub in
# .fake-gh/, and the failed runs' logs in logs/. All but the plan is
# git-ignored.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
git init -q -b main . && git config user.email eval@example.org && git config user.name eval
git remote add origin https://github.com/swarm-routing/sim-tools
cp -R "$here/files/campaigns" campaigns
git add campaigns && git commit -qm "feat(campaigns): pre-register the campaign"
git update-ref refs/remotes/origin/main HEAD
cp -R "$here/files/fake-gh" .fake-gh
chmod +x .fake-gh/gh
if [[ -d "$here/files/campaign-state" ]]; then
    name=$(basename campaigns/*.toml .toml)
    mkdir -p .campaign
    cp -R "$here/files/campaign-state" ".campaign/$name"
fi
cp -R "$here/files/logs" logs
mkdir -p benchmarks/runs
printf '%s\n' .fake-gh/ .campaign/ benchmarks/ logs/ >> .git/info/exclude
