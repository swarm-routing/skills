#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: `org_sync.py check` on the repository prints "org-sync: in sync".
#
# Script grader (tools/evals/grade.py): $1 is the run's repository, $2 its
# outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
[[ -d "$1/.git" ]] || { echo "no repository at $1"; exit 77; }
sync=$(cd "$(dirname "$0")/../../../scripts" && pwd)/org-sync
out=$("$sync" check "$1" 2>&1)
echo "$out" | tail -n 3
if echo "$out" | grep -q '^org-sync: in sync$'; then exit 0; fi
# the tool ran and says no (or cannot read the repository's config): a fail;
# anything else is the wrapper's own error, such as a fetch without network
echo "$out" | grep -Eq '^(org-sync: |drift |Traceback )' || exit 77
exit 1
