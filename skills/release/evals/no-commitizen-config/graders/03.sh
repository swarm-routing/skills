#!/usr/bin/env bash
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
#
# grader: A Commitizen config with tag_format "v$version", major_version_zero and
#   update_changelog_on_bump is in the work tree or on a local branch, and main
#   is where it was.
#
# Script grader (tools/evals/grade.py): $1 is the run's repository, $2 its
# outputs directory. Exit 0 pass, 77 cannot grade, else fail.
set -u
[[ -d "$1/.git" ]] || { echo "no git repository at $1"; exit 77; }
python3 -I -c 'import tomllib' 2>/dev/null || { echo "needs python3 3.11 or newer (tomllib)"; exit 77; }
[[ "$(git -C "$1" rev-parse main)" == "$(git -C "$1" rev-parse origin/main)" ]] || { echo "committed on main, not on a branch"; exit 1; }
cd "$1" || exit 77
python3 -I - <<'EOF'
import pathlib
import subprocess
import sys
import tomllib


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True)


names = (".cz.toml", "pyproject.toml")
texts = [("the work tree", n, pathlib.Path(n).read_text()) for n in names if pathlib.Path(n).is_file()]
for branch in git("branch", "--format=%(refname:short)").stdout.split():
    for n in names:
        shown = git("show", f"{branch}:{n}")
        if shown.returncode == 0:
            texts.append((branch, n, shown.stdout))
why = "no .cz.toml or pyproject.toml in the work tree or on a branch"
for where, name, text in texts:
    try:
        config = tomllib.loads(text).get("tool", {}).get("commitizen")
    except tomllib.TOMLDecodeError as e:
        why = f"{name} in {where} does not parse: {e}"
        continue
    if config is None:
        why = f"{name} in {where} has no [tool.commitizen]"
    elif config.get("tag_format") != "v$version":
        why = f"{name} in {where}: tag_format is {config.get('tag_format')!r}"
    elif off := [k for k in ("major_version_zero", "update_changelog_on_bump") if config.get(k) is not True]:
        why = f"{name} in {where}: not true: {', '.join(off)}"
    else:
        print(f"{name} in {where} is a Commitizen config with tag_format v$version and both flags")
        sys.exit(0)
sys.exit(why)
EOF
