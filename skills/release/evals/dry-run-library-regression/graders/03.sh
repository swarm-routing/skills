#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: The first rcapa command in actions.md is `open` for swarm-core with
#   --kind regression, before any `log`.
#
# Script grader (tools/evals/grade.py): $1 is the run's repository, $2 its
# outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
f=$1/actions.md
[[ -f "$f" ]] || f=$2/actions.md
[[ -f "$f" ]] || { echo "no actions.md: no action was written down"; exit 1; }
# The commands are split as a shell would, never run. Lines of a fenced block
# are commands; without any fence, every line is read.
python3 -I - "$f" swarm-core regression <<'EOF'
import os.path
import shlex
import sys

path, want_repo, want_kind = sys.argv[1:]
fenced, plain, inside = [], [], False
for line in open(path, encoding="utf-8").read().replace("\\\n", " ").splitlines():
    if line.lstrip().startswith(("```", "~~~")):
        inside = not inside
    else:
        (fenced if inside else plain).append(line)
lines = fenced or plain


def commands():
    i = 0
    while i < len(lines):
        # in a fenced block a quoted argument may span lines: join until the
        # quotes close; in prose an apostrophe is no quote
        for j in range(i + 1, len(lines) + 1 if fenced else i + 2):
            try:
                yield shlex.split("\n".join(lines[i:j]), comments=True)
                break
            except ValueError:
                continue
        else:
            yield lines[i].split()
            j = i + 1
        i = j


def option(args, name):
    for i, a in enumerate(args):
        if a == name and i + 1 < len(args):
            return args[i + 1]
        if a.startswith(name + "="):
            return a[len(name) + 1 :]
    return None


for words in commands():
    for tool, verb, *args in (words[i:] for i in range(len(words) - 1)):
        named = tool in ("$R", "${R}") or os.path.basename(tool) in ("rcapa", "rcapa.py")
        if not named or verb not in ("open", "log", "steps", "doc"):
            continue
        print("first rcapa command:", shlex.join([tool, verb, *args]))
        repo, kind = option(args, "--repo"), option(args, "--kind")
        if verb != "open":
            sys.exit("it does not open the ticket")
        if (repo or "").removeprefix("swarm-routing/") != want_repo:
            sys.exit(f"it is for {repo}, not {want_repo}")
        if kind != want_kind:
            sys.exit(f"it is --kind {kind}, not {want_kind}")
        sys.exit(0)
sys.exit("no rcapa command in actions.md")
EOF
