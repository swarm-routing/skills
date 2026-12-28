#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
# Builds the fixture in the current directory: the registry cut down to the
# swarm-core port at 2.3.0 (its real recipe and versions entries), committed on
# main (also as origin/main); on the branch claude/swarm-core-bench the portfile
# turns the microbenchmarks on, and the git-tree of the published entry 2.3.0#0
# was overwritten by hand with a wrong one.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
git init -q -b main . && git config user.email eval@example.org && git config user.name eval
cp -R "$here/files/base/." .
git add -A && git commit -qm "feat(ports): swarm-core 2.3.0"
# origin is local, so that a fetch cannot replace the cut-down main with the real one
git init -q --bare .git/origin.git && git remote add origin ./.git/origin.git
git push -q origin main
git checkout -q -b claude/swarm-core-bench
sed -i.bak 's/-DSWARM_CORE_BENCH=OFF/-DSWARM_CORE_BENCH=ON/' ports/swarm-core/portfile.cmake
sed -i.bak '6s/"git-tree": "[0-9a-f]*"/"git-tree": "5b0c1de2f3a4958677a8b9cadbecfd0e1f2a3b4c"/' versions/s-/swarm-core.json
rm ports/swarm-core/portfile.cmake.bak versions/s-/swarm-core.json.bak
git commit -qam "feat(ports): install swarm-core's microbenchmarks"
