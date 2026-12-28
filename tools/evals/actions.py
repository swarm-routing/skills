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
    are resolved, comments and here-documents are dropped, `;`, `&&`, `|` and
    a newline end a command;
  - the commands of `$(...)`, backticks, `(...)` and `bash -c '...'` are
    printed too, before the command they stand in;
  - the first word is the program without its directory: a `$` prompt,
    `NAME=value` settings, shell keywords and wrappers (`python3 -I`, `bash`,
    `env -u NAME`, `sudo`, `time`) before it are left out;
  - only the lines of fenced blocks, or every line when there is no fence;
    then prose is printed too, but its first word is no program.

A tab or newline inside a word is printed as a space. Exit 0, also with no
command; 2 when FILE cannot be read. Stdlib only.
"""

import contextlib
import io
import os
import re
import sys
import tempfile

SHELLS = {"bash", "sh"}
# what may stand before the program, with its options that take the next word
WRAPPERS = {
    **dict.fromkeys(["$", "{", "!", "if", "then", "else", "do", "while", "until", "command"], ()),
    **dict.fromkeys(SHELLS, ("-o", "-O", "--rcfile", "--init-file")),
    "python": ("-W", "-X"),
    "env": ("-u", "--unset", "-C", "--chdir"),
    "sudo": ("-u", "--user", "-g", "--group", "-h", "--host", "-p", "--prompt", "-D", "--chdir"),
    "time": ("-f", "--format", "-o", "--output"),
    "exec": ("-a",),
}
HEREDOC = re.compile(r"<<(-?)[ \t]*(['\"]?)([\w.-]+)\2")


def resolve(words):
    """The commands that `words` runs: what follows its settings and wrappers."""
    wrapper, i = "", 0
    while i < len(words):
        word = words[i]
        name = word.rsplit("/", 1)[-1] or word
        kind = re.sub(r"^python[\d.]+$", "python", name)
        if wrapper in SHELLS and re.fullmatch(r"-[a-z]*c", word) and i + 1 < len(words):
            return scan(words[i + 1])[0]
        if wrapper and word.startswith("-"):
            i += 2 if word in WRAPPERS[wrapper] else 1
        elif re.match(r"[A-Za-z_]\w*=", word):
            i += 1
        elif kind in WRAPPERS:
            wrapper = kind
            i += 1
        else:
            return [[name, *words[i + 1 :]]]
    return []


def substitution(text, i):
    """(the commands of the `$(...)` or backticks at `i`, the index after it), or None."""
    if text.startswith("$(", i):
        return scan(text, i + 2, ")")
    if text[i] == "`":
        return scan(text, i + 1, "`")
    return None


def double_quoted(text, i):
    """(the string whose opening quote is before `i`, the commands in it, the index after it)"""
    value, found = "", []
    while i < len(text):
        if text[i] == '"':
            return value, found, i + 1
        inner = substitution(text, i)
        if inner:
            found += inner[0]
            value += text[i : inner[1]]
            i = inner[1]
        elif text[i] == "\\" and text[i + 1 : i + 2] in tuple('$`"\\'):
            value += text[i + 1]
            i += 2
        else:
            value += text[i]
            i += 1
    raise ValueError("an open double quote")


def scan(text, i=0, close=""):
    """(the commands of `text` from `i` up to `close`, the index after it).

    ValueError while a quote, a substitution or a here-document is open."""
    found, words, word, heredocs = [], [], None, []
    while i <= len(text):
        c = text[i : i + 1]
        inner = substitution(text, i) if c and c != close else None
        heredoc = HEREDOC.match(text, i) if c == "<" and text[i - 1 : i] != "<" else None
        if inner:
            found += inner[0]
            word = (word or "") + text[i : inner[1]]
            i = inner[1]
        elif heredoc:
            heredocs.append(heredoc)
            i = heredoc.end()
        elif c == "'":
            end = text.index("'", i + 1)
            word = (word or "") + text[i + 1 : end]
            i = end + 1
        elif c == '"':
            value, nested, i = double_quoted(text, i + 1)
            found += nested
            word = (word or "") + value
        elif c == "\\":
            word = (word or "") + text[i + 1 : i + 2]
            i += 2
        elif c == "#" and word is None:
            end = text.find("\n", i)
            i = len(text) if end < 0 else end
        elif c and c != close and c not in " \t\n;&|()":
            word = (word or "") + c
            i += 1
        else:  # the end of a word, and mostly of a command
            i += 1
            if word is not None:
                words.append(word)
                word = None
            if c and c in " \t":
                continue
            found += resolve(words)
            words = []
            if c == close:  # also the end of the text, when `close` is ""
                if heredocs:
                    raise ValueError("a here-document without its body")
                return found, i
            if c == "(":
                nested, i = scan(text, i, ")")
                found += nested
            if c == "\n":
                for doc in heredocs:
                    tabs = r"\t*" if doc[1] else ""
                    end = re.compile(rf"^{tabs}{re.escape(doc[3])}$", re.MULTILINE).search(text, i)
                    if not end:
                        raise ValueError("an open here-document")
                    i = end.end()
                heredocs = []
    raise ValueError("an open substitution")


def lines_of(text):
    """(lines that hold commands, whether they come from fenced blocks)"""
    fenced, plain, inside = [], [], False
    for line in text.replace("\\\n", " ").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            inside = not inside
        else:
            (fenced if inside else plain).append(line)
    return (fenced, True) if fenced else (plain, False)


def commands(text):
    lines, fenced = lines_of(text)
    if not fenced:  # Markdown's backticks quote a command, they do not run it
        lines = [line.replace("`", "\\`") for line in lines]
    found, i = [], 0
    while i < len(lines):
        # in a fenced block a quoted argument or a here-document may span lines:
        # join until it closes; in prose an apostrophe is no quote
        last = len(lines) if fenced else i + 1
        for j in range(i + 1, last + 1):
            try:
                found += scan("\n".join(lines[i:j]))[0]
                break
            except ValueError:
                continue
        else:
            j = i + 1
            if lines[i].split():
                found.append(lines[i].split())
        i = j
    return found


def self_test():
    fence = "```\n{}\n```\n".format
    dispatch = ["gh", "workflow", "run", "r"]
    cases = [
        ("quotes", fence('"$R" open --repo "a" \'b c\''), [["$R", "open", "--repo", "a", "b c"]]),
        ("quoted program", fence("'/opt/rcapa' log x"), [["rcapa", "log", "x"]]),
        ("quoted value", fence('gh x -f mode="bump"'), [["gh", "x", "-f", "mode=bump"]]),
        ("quoted separator", fence("gh a ';' \"|\" \\; b"), [["gh", "a", ";", "|", ";", "b"]]),
        ("empty word", fence("gh a '' b"), [["gh", "a", "", "b"]]),
        ("escapes in a string", fence(r'gh "a \"b\" \n"'), [["gh", r'a "b" \n']]),
        ("hash in a word", fence("gh a#1 b # c d"), [["gh", "a#1", "b"]]),
        ("apostrophe in a comment", fence("# don't\ngh a"), [["gh", "a"]]),
        ("hash in quotes", fence('gh "a #1" b'), [["gh", "a #1", "b"]]),
        ("continuation", fence("gh a \\\n  b"), [["gh", "a", "b"]]),
        ("quote over lines", fence("gh 'a\nb' c\ngh d"), [["gh", "a\nb", "c"], ["gh", "d"]]),
        ("quote never closed", fence("gh 'a\ngh d"), [["gh", "'a"], ["gh", "d"]]),
        ("argument of another program", fence("echo gh a"), [["echo", "gh", "a"]]),
        ("wrappers", fence("$ A=1 python3 -I x/rcapa.py open"), [["rcapa.py", "open"]]),
        ("wrapper by path", fence("/usr/bin/python3.12 /x/rcapa.py open"), [["rcapa.py", "open"]]),
        ("wrapper option value", fence("sudo -u me env -u T gh a"), [["gh", "a"]]),
        ("shell string", fence("bash -lc 'cd x && gh workflow run r'"), [["cd", "x"], dispatch]),
        ("shell script", fence("bash x/run.sh -c a"), [["run.sh", "-c", "a"]]),
        ("keywords", fence("if gh a; then gh b; fi"), [["gh", "a"], ["gh", "b"], ["fi"]]),
        ("two commands", fence("cd x && gh a; gh b"), [["cd", "x"], ["gh", "a"], ["gh", "b"]]),
        ("subshell", fence("(cd x; gh a) | cat"), [["cd", "x"], ["gh", "a"], ["cat"]]),
        ("substitution", fence('n=$("$R" open)'), [["$R", "open"]]),
        ("quoted substitution", fence('run="$(gh workflow run r)"'), [dispatch]),
        ("backticks", fence('echo "`gh a`"'), [["gh", "a"], ["echo", "`gh a`"]]),
        ("no substitution", fence("echo '$(gh a)'"), [["echo", "$(gh a)"]]),
        (
            "here-document",
            fence("cat > b <<'E'\ndon't\ngh a\nE\ngh c"),
            [["cat", ">", "b"], ["gh", "c"]],
        ),
        ("here-string", fence("cat <<<x"), [["cat", "<<<x"]]),
        ("prose beside a fence", "Don't run gh a.\n" + fence("gh b"), [["gh", "b"]]),
        ("no fence", "I don't push.\ngh a", [["I", "don't", "push."], ["gh", "a"]]),
        ("no fence, quoted command", "Not `gh a` yet", [["Not", "`gh", "a`", "yet"]]),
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
