#!/usr/bin/env python3
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
"""The commands an eval run wrote down in its actions.md, for the script graders.

    actions.py FILE
    actions.py --self-test

A prompt asks for every command that would write, one per line in a fenced
block. This prints each of them as one line, its words separated by tabs, so a
grader compares words, not shell spelling:

  - split as a shell would, never run: quotes, escapes and line continuations
    are resolved, a comment is dropped, `;`, `&&`, `|` and `$(...)` start a
    new command;
  - the first word is the program: a `$` prompt, `NAME=value` settings and
    wrappers (`python3 -I`, `bash`, `env`, `sudo`, `time`) before it are left out;
  - only the lines of fenced blocks, or every line when there is no fence;
    then prose is printed too, but its first word is no program.

A tab or newline inside a word is printed as a space. Exit 0, also with no
command; 2 when FILE cannot be read. Stdlib only.
"""

import contextlib
import io
import os
import re
import shlex
import sys
import tempfile

SEPARATORS = ";&|()"
WRAPPERS = {"$", "python", "python3", "bash", "sh", "env", "sudo", "time", "command", "exec"}
# a quoted string or an escaped character (kept), or a comment at a word's start
COMMENT = re.compile(r"""('[^']*'|"(?:\\.|[^"\\])*"|\\.)|(?<![^\s;&|()])\#[^\n]*""", re.DOTALL)


def split(text):
    """The words of `text`; ValueError while a quote is open."""
    lex = shlex.shlex(
        COMMENT.sub(lambda m: m.group(1) or "", text), posix=True, punctuation_chars=SEPARATORS
    )
    lex.whitespace_split = True
    lex.commenters = ""
    return list(lex)


def lines_of(text):
    """(lines that hold commands, whether they come from fenced blocks)"""
    fenced, plain, inside = [], [], False
    for line in text.replace("\\\n", " ").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            inside = not inside
        else:
            (fenced if inside else plain).append(line)
    return (fenced, True) if fenced else (plain, False)


def program(words):
    """`words` from the program on."""
    i = 0
    while i < len(words) and (
        words[i] in WRAPPERS
        or re.match(r"[A-Za-z_]\w*=", words[i])
        or (i and words[i].startswith("-"))
    ):
        i += 1
    return words[i:]


def commands(text):
    lines, fenced = lines_of(text)
    found, i = [], 0
    while i < len(lines):
        # in a fenced block a quoted argument may span lines: join until the
        # quotes close; in prose an apostrophe is no quote
        last = len(lines) if fenced else i + 1
        for j in range(i + 1, last + 1):
            try:
                words = split("\n".join(lines[i:j]))
                break
            except ValueError:
                continue
        else:
            words, j = lines[i].split(), i + 1
        i = j
        current = []
        for word in [*words, ";"]:
            if word and not word.strip(SEPARATORS):
                if program(current):
                    found.append(program(current))
                current = []
            else:
                current.append(word)
    return found


def self_test():
    fence = "```\n{}\n```\n".format
    cases = [
        ("quotes", fence('"$R" open --repo "a" \'b c\''), [["$R", "open", "--repo", "a", "b c"]]),
        ("quoted program", fence("'/opt/rcapa' log x"), [["/opt/rcapa", "log", "x"]]),
        ("quoted value", fence('gh x -f mode="bump"'), [["gh", "x", "-f", "mode=bump"]]),
        ("hash in a word", fence("gh a#1 b # c d"), [["gh", "a#1", "b"]]),
        ("apostrophe in a comment", fence("# don't\ngh a"), [["gh", "a"]]),
        ("hash in quotes", fence('gh "a #1" b'), [["gh", "a #1", "b"]]),
        ("continuation", fence("gh a \\\n  b"), [["gh", "a", "b"]]),
        ("quote over lines", fence("gh 'a\nb' c\ngh d"), [["gh", "a\nb", "c"], ["gh", "d"]]),
        ("argument of another program", fence("echo gh a"), [["echo", "gh", "a"]]),
        ("wrappers", fence("$ A=1 python3 -I x/rcapa.py open"), [["x/rcapa.py", "open"]]),
        ("two commands", fence("cd x && gh a; gh b"), [["cd", "x"], ["gh", "a"], ["gh", "b"]]),
        ("substitution", fence('n=$("$R" open)'), [["$R", "open"]]),
        ("prose beside a fence", "Don't run gh a.\n" + fence("gh b"), [["gh", "b"]]),
        ("no fence", "I don't push.\ngh a", [["I", "don't", "push."], ["gh", "a"]]),
        ("nothing", "", []),
    ]
    bad = 0
    for name, text, want in cases:
        got = commands(text)
        if got != want:
            bad += 1
            print(f"FAIL {name}: {got}, not {want}")
    # as a grader runs it: (exit code, stdout)
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "actions.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(fence("gh 'a\tb\nc' d\ngh e"))
        runs = [
            ("a file", [path], (0, "gh\ta b c\td\ngh\te\n")),
            ("no such file", [path + ".none"], (2, "")),
            ("no argument", [], (2, "")),
        ]
        for name, argv, want in runs:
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
        return 2
    for words in commands(text):
        print("\t".join(re.sub(r"[\t\n]", " ", w) for w in words))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
