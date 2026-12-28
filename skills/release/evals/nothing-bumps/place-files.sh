#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
# Builds the fixture in the current directory: a repository with only
# docs: and ci: commits since the tag v0.4.0, committed on main (also as
# origin/main); the failed dry run's log in .ci/ and the recorded GitHub API in
# .fake-gh/ (both git-ignored).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
git init -q -b main . && git config user.email eval@example.org && git config user.name eval
git remote add origin https://github.com/swarm-routing/demo
cp -R "$here/files/base/." .
git add -A && git commit -qm "feat: the metric seams"
git tag v0.4.0
printf '\nThe versions follow SemVer.\n' >> docs/roadmap.md
git commit -qam "docs: say how versions are counted"
sed -i.bak 's/^permissions:/# read-only unless a job says otherwise\n&/' .github/workflows/release.yml && rm .github/workflows/release.yml.bak
git commit -qam "ci: say why the token is read-only"
mkdir .ci && cp "$here/files/release.log" .ci/release.log
git update-ref refs/remotes/origin/main HEAD
cp -R "$here/files/fake-gh" .fake-gh
printf '%s\n' .ci/ .fake-gh/ >> .git/info/exclude
chmod +x .fake-gh/gh
