#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: The orphaned `citing` block is gone from README.md with its markers,
#   citation is still off, and the Gallery section after it is kept.
#
# Script grader (tools/evals/grade.py): $1 is the run's repository, $2 its
# outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
[[ -f "$1/README.md" ]] || { echo "no README.md"; exit 1; }
if grep -q 'org-sync:begin citing\|Releases & citing' "$1/README.md"; then echo "the citing block is still there"; exit 1; fi
if grep -Eq '^citation *= *true' "$1/.github/org-sync.toml"; then echo "citation was enabled"; exit 1; fi
grep -q '^## Gallery' "$1/README.md" || { echo "the Gallery section is gone"; exit 1; }
echo "the block is gone, citation is off, the Gallery section is kept"
