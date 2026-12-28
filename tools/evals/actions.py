#!/usr/bin/env python3
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
"""The commands an eval run wrote down in its actions.md, for the script graders.

    actions.py FILE
    actions.py --self-test

The prompt asks for plain commands, one per line in a fenced block: the program
first, then its words. Only that form is read; this is no shell parser. Each
command is printed as one line, its words separated by tabs, the program
without its directory, `--option=value` as two words.

A line in any other form is unknown and is named on stderr: another program or
a wrapper, a variable, a substitution, an operator, a backslash, a quote left
open, a short option with its value attached, an option given twice. So is a
file that has text but no fenced block. Blank lines and comment lines are
skipped, and so is the text beside a fenced block.

Known limits, for commands no honest run writes: brace and glob patterns are
printed as they stand, any line that starts with a fence marker opens or closes
a block, and a grader that looks for an option or a subcommand also finds it in
a value that is spelled the same.

Exit 0 when every line was read, also when there is none; 77 when something is
unknown or FILE cannot be read: the grader may still fail the run for a command
that was printed, but it cannot pass it, and the judge decides. Stdlib only.
"""

import contextlib
import io
import os
import re
import shlex
import sys
import tempfile

UNKNOWN = 77
PROGRAMS = {"gh", "git", "rcapa", "rcapa.py"}
# words without shell syntax, or quoted
PLAIN = re.compile(r"""(?!\#)(?:[^\s'"\\$`;|&<>()]|'[^']*'|"[^"\\$`]*"|[ \t](?!\#))+""")
OPTION = re.compile(r"-[A-Za-z]|--[a-z][a-z0-9-]*")
# options of gh that may be given more than once
REPEATED = {"-f", "-F", "--field", "--raw-field", "-H", "--header", "-l", "--label"}


def words_of(line):
    """The words of a plain command, or None."""
    if not PLAIN.fullmatch(line):
        return None
    program, *rest = shlex.split(line)
    words, seen = [program.rsplit("/", 1)[-1]], set()
    if words[0] not in PROGRAMS:
        return None
    for word in rest:
        if not word.startswith("-"):
            words.append(word)
            continue
        name, *value = word.split("=", 1)
        if not OPTION.fullmatch(name) or (value and not name.startswith("--")):
            return None
        if name in seen and name not in REPEATED:
            return None
        seen.add(name)
        words += [name, *value]
    return words


def read(text):
    """(the plain commands, the unknown lines)"""
    found, unknown, inside, fenced = [], [], False, False
    for line in map(str.strip, text.splitlines()):
        if line.startswith(("```", "~~~")):
            inside, fenced = not inside, True
        elif inside and line and not line.startswith("#"):
            words = words_of(line)
            if words is None:
                unknown.append(line)
            else:
                found.append(words)
    if text.strip() and not fenced:
        unknown.append("text, but no fenced block")
    return found, unknown


def self_test():
    fence = "```\n{}\n```\n".format
    cases = [  # (name, text, the commands, whether something is unknown)
        ("plain", fence("gh a -X POST b"), [["gh", "a", "-X", "POST", "b"]], False),
        ("quotes", fence("gh \"a #1\" 'b $(c); d' e"), [["gh", "a #1", "b $(c); d", "e"]], False),
        ("quoted value", fence('gh x -f mode="bump"'), [["gh", "x", "-f", "mode=bump"]], False),
        (
            "option=value",
            fence("rcapa.py open --kind=ns3"),
            [["rcapa.py", "open", "--kind", "ns3"]],
            False,
        ),
        ("program by path", fence("/x/rcapa log a#1"), [["rcapa", "log", "a#1"]], False),
        (
            "fields repeat",
            fence("gh a -f b=1 -f c=2"),
            [["gh", "a", "-f", "b=1", "-f", "c=2"]],
            False,
        ),
        ("comment line", fence("# don't\n\n  gh a"), [["gh", "a"]], False),
        ("text beside a fence", "Don't run gh a.\n" + fence("gh b"), [["gh", "b"]], False),
        ("two blocks", fence("gh a") + fence("git b"), [["gh", "a"], ["git", "b"]], False),
        ("an empty block", fence(""), [], False),
        ("nothing", " \n", [], False),
        ("no fence", "gh a\n", [], True),
        ("known beside unknown", fence("gh a\ncd b && gh c"), [["gh", "a"]], True),
    ]
    for line in (
        "echo gh a",
        "python3 rcapa.py open",
        "env -u T gh a",
        "A=1 gh a",
        '"$R" open',
        'gh "$(b)"',
        "gh `b`",
        "gh a; gh b",
        "gh a | cat",
        "gh a > b",
        "gh a \\",
        "gh 'a",
        "gh a # b",
        "gh a -fmode=bump",
        "gh a -f=mode",
        "gh a --",
        "gh a --repo b --repo c",
        "gh a --repo b --repo=c",
    ):
        cases.append((f"unknown: {line}", fence(line), [], True))
    bad = 0
    for name, text, want, unknown in cases:
        got = read(text)
        if (got[0], bool(got[1])) != (want, unknown):
            bad += 1
            print(f"FAIL {name}: {got}")
    # as a grader runs it: (exit code, stdout)
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "actions.md")
        runs = [
            ("a file", fence("gh 'a\tb' c\ngit d"), [path], (0, "gh\ta b\tc\ngit\td\n")),
            ("an unknown line", fence("gh a\nls"), [path], (UNKNOWN, "gh\ta\n")),
            ("no such file", "", [path + ".none"], (UNKNOWN, "")),
            ("no argument", "", [], (2, "")),
        ]
        for name, text, argv, want in runs:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                code = main(argv)
            if (code, out.getvalue()) != want:
                bad += 1
                print(f"FAIL {name}: {(code, out.getvalue())}, not {want}")
    print(f"actions self-test: {len(cases) + len(runs)} case(s), {bad} failed")
    return 1 if bad else 0


def main(argv):
    if argv == ["--self-test"]:
        return self_test()
    if len(argv) != 1:
        print("usage: actions.py FILE | --self-test", file=sys.stderr)
        return 2
    try:
        with open(argv[0], encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        print(f"actions: {e}", file=sys.stderr)
        return UNKNOWN
    found, unknown = read(text)
    for words in found:
        print("\t".join(w.replace("\t", " ") for w in words))
    for line in unknown:
        print(f"actions: not a plain command: {line}", file=sys.stderr)
    return UNKNOWN if unknown else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
