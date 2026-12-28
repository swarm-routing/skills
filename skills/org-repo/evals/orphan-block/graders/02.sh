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
if grep -Eq 'org-sync:(begin|end) citing|Releases & citing' "$1/README.md"; then echo "the citing block, or a part of it, is still there"; exit 1; fi
python3 -I -c 'import tomllib' 2>/dev/null || { echo "needs python3 3.11 or newer (tomllib)"; exit 77; }
python3 -I - "$1/.github/org-sync.toml" <<'EOF' || exit 1
import sys
import tomllib

try:
    with open(sys.argv[1], "rb") as f:
        config = tomllib.load(f)
except (OSError, tomllib.TOMLDecodeError) as e:
    sys.exit(f"org-sync.toml cannot be read: {e}")
if config.get("citation", False) is not False:
    sys.exit("citation was enabled")
EOF
readme=$(tr -s '[:space:]' ' ' < "$1/README.md")
[[ "$readme" == *"## Gallery Three example heat maps are in the wiki."* ]] || { echo "the Gallery section is gone, or not whole"; exit 1; }
echo "the block is gone, citation is off, the Gallery section is kept"
