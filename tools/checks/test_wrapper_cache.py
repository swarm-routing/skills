#!/usr/bin/env python3
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
"""Self-test for the cached-checkout block every skills/*/scripts/* wrapper
carries: the wrappers run against local bare repositories (SWARM_ROUTING_GIT)
with two refs, concurrently, and a tool that is running keeps its files while
another session moves the same ref. Needs git, tar and bash; no network.

Cases:
  - five wrappers start at once on an empty cache (with flock, and again with
    no flock on PATH, where nothing is locked): all succeed, each ref in its own dir;
  - a tool started on `main` keeps reading the commit it started from while a
    second wrapper fetches a newer `main` and runs it, and a third runs `other`;
  - the snapshot is not a git checkout and lives in a per-ref directory;
  - refs that differ only in a character a directory name cannot hold
    (rel/v1, rel_v1) get two directories;
  - without flock, two runs that publish the same commit both use the one
    snapshot; a killed run or one that cannot write blocks nobody, and its files
    go after 7 days; the lock.d of an older version is ignored (#125);
  - token-audit installed alone (skills.sh layout) falls back to its last
    snapshot when the fetch fails; an org-tools wrapper fails instead.
"""

import os
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
W = {
    "fidelity": os.path.join(ROOT, "skills/fidelity-sheet/scripts/fidelity"),
    "org-tool": os.path.join(ROOT, "skills/references/scripts/org-tool"),
    "lit-search": os.path.join(ROOT, "skills/lit-search/scripts/lit-search"),
    "org-sync": os.path.join(ROOT, "skills/org-repo/scripts/org-sync"),
    "pr-status": os.path.join(ROOT, "skills/pr-shepherd/scripts/pr-status"),
}

# The fake tool: prints its data file, optionally after waiting for a go file,
# so the test can move the ref while it runs.
TOOL = """import os, sys, time
here = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
if args and args[0] == "wait":
    open(args[1], "w").close()
    while not os.path.exists(args[2]):
        time.sleep(0.05)
print(open(os.path.join(here, "data.txt")).read().strip(), here)
"""

failed = 0


def check(cond, what):
    global failed
    print(("ok    " if cond else "FAIL  ") + what)
    if not cond:
        failed += 1


def git(cwd, *args):
    subprocess.run(["git", "-C", cwd, *args], check=True, capture_output=True)


def commit(work, files, msg):
    for path, text in files.items():
        p = os.path.join(work, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(text)
    git(work, "add", "-A")
    git(work, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", msg)


def remote(base, name, tools):
    """A bare repo base/name holding each tool beside a data.txt: "A" on
    branch main, "OTHER" on branch other, "SLASH" on rel/v1, "UNDER" on rel_v1."""
    work = os.path.join(base, "work-" + name)
    git(base, "init", "-q", "-b", "main", work)

    def data(text):
        return {os.path.join(os.path.dirname(t), "data.txt"): text for t in tools}

    commit(work, {**{t: TOOL for t in tools}, **data("A")}, "A")
    git(work, "checkout", "-qb", "other")
    commit(work, data("OTHER"), "other")
    for branch, text in (("rel/v1", "SLASH"), ("rel_v1", "UNDER")):
        git(work, "checkout", "-qb", branch, "main")
        commit(work, data(text), text)
    git(work, "checkout", "-q", "main")
    bare = os.path.join(base, "remote", name)
    git(base, "clone", "-q", "--bare", work, bare)
    git(work, "remote", "add", "origin", bare)
    return work


def env_for(base, cache, path=None, **extra):
    e = {k: v for k, v in os.environ.items() if not k.startswith(("ORG_", "SKILLS_TOOLS"))}
    e.update(XDG_CACHE_HOME=cache, SWARM_ROUTING_GIT="file://" + base + "/remote")
    if path is not None:
        e["PATH"] = path
    e.update(extra)
    return e


def run_all(cmds, env):
    procs = [
        subprocess.Popen(
            c, env={**env, **e}, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        for c, e in cmds
    ]
    return [(p.wait(), *p.communicate()) for p in procs]


def no_flock_path(base, name="bin-noflock"):
    """A PATH with every command the wrappers use, and no flock: one directory of
    links per PATH directory, in PATH's order, so a wrapper script in front of a
    command (a session's guard around rm) still finds the real one after itself."""
    cmds = (
        "git",
        "tar",
        "mktemp",
        "mkdir",
        "find",
        "touch",
        "cat",
        "tr",
        "grep",
        "od",
        "sh",
        "sleep",
        "rm",
        "mv",
        "dirname",
        "python3",
        "bash",
        "env",
    )
    dirs = []
    for i, src in enumerate(os.environ["PATH"].split(os.pathsep)):
        found = [c for c in cmds if src and shutil.which(c, path=src)]
        if found:
            dirs.append(os.path.join(base, name, str(i)))
            os.makedirs(dirs[-1])
            for cmd in found:
                os.symlink(os.path.join(src, cmd), os.path.join(dirs[-1], cmd))
    path = os.pathsep.join(dirs)
    for cmd in cmds:
        assert shutil.which(cmd, path=path), cmd
    return path


def pause_path(base, name, path, cmd, pattern):
    """PATH with a `cmd` in front that, the first time an argument matches the
    shell pattern, creates <dir>/at and waits for <dir>/go, then runs the real
    one: it stops a wrapper at a chosen step. Returns (PATH, dir)."""
    d = os.path.join(base, name)
    os.makedirs(d, exist_ok=True)
    shim = os.path.join(d, cmd)
    with open(shim, "w") as f:
        f.write(f"""#!/usr/bin/env bash
d={d}
for a in "$@"; do
    case "$a" in
        {pattern}) if [ ! -e "$d/at" ]; then
            : >"$d/at"
            while [ ! -e "$d/go" ]; do sleep 0.05; done
        fi ;;
    esac
done
PATH={path} exec {cmd} "$@"
""")
    os.chmod(shim, 0o755)
    return d + os.pathsep + path, d


def wait_for(cond, seconds=30):
    end = time.time() + seconds
    while not cond() and time.time() < end:
        time.sleep(0.05)
    return cond()


def start(env, **kw):
    return subprocess.Popen(
        [W["fidelity"]],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
        **kw,
    )


def main():
    for tool in ("git", "tar", "bash"):
        if not shutil.which(tool):
            print(f"skip  {tool} not found")
            return 0
    base = tempfile.mkdtemp(prefix="wrapper-cache-")
    try:
        org = remote(
            base,
            ".github",
            [
                "tools/fidelity/fidelity.py",
                "tools/lit-search/lit_search.py",
                "tools/org-sync/org_sync.py",
                "tools/pr-status/pr_status.py",
            ],
        )
        remote(base, "skills", ["tools/token-audit/token_audit.py"])

        for label, path in (("flock", None), ("no flock", no_flock_path(base))):
            cache = os.path.join(base, "cache-" + label.split()[0])
            env = env_for(base, cache, path)
            res = run_all(
                [
                    ([W["fidelity"]], {}),
                    ([W["org-tool"], "fidelity"], {}),
                    ([W["lit-search"]], {"ORG_TOOLS_REF": "other"}),
                    ([W["org-sync"]], {"ORG_SYNC_REF": "other"}),
                    ([W["pr-status"]], {}),
                ],
                env,
            )
            outs = [o.split()[0] if o else "" for _, o, _ in res]
            check(
                all(rc == 0 for rc, _, _ in res) and outs == ["A", "A", "OTHER", "OTHER", "A"],
                f"{label}: five wrappers at once on an empty cache, two refs: {outs}"
                + "".join(f"\n      {e.strip()}" for rc, _, e in res if rc),
            )
            dirs = sorted(os.listdir(os.path.join(cache, "swarm-routing/checkouts/github")))
            check(dirs == ["main", "other"], f"{label}: one cache dir per ref: {dirs}")

        # A running tool keeps its commit while main moves under it.
        cache = os.path.join(base, "cache-race")
        env = env_for(base, cache)
        started, go = os.path.join(base, "started"), os.path.join(base, "go")
        first = subprocess.Popen(
            [W["fidelity"], "wait", started, go],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        deadline = time.time() + 60
        while not os.path.exists(started) and first.poll() is None and time.time() < deadline:
            time.sleep(0.05)
        check(os.path.exists(started), "the first tool is running on main@A")
        commit(org, {"tools/fidelity/data.txt": "B"}, "B")
        git(org, "push", "-q", "origin", "main")
        res = run_all(
            [([W["org-tool"], "fidelity"], {}), ([W["lit-search"]], {"ORG_TOOLS_REF": "other"})],
            env,
        )
        open(go, "w").close()
        out1, err1 = first.communicate(timeout=60)
        check(
            res[0][0] == 0 and res[0][1].startswith("B "),
            f"a second session fetches main@B and runs it: {res[0][1].strip()!r}",
        )
        check(
            res[1][0] == 0 and res[1][1].startswith("OTHER "),
            f"a third session runs `other` meanwhile: {res[1][1].strip()!r}",
        )
        check(
            first.returncode == 0 and out1.startswith("A "),
            f"the first tool still reads main@A after the update: {out1.strip()!r} {err1.strip()}",
        )
        snap_a, snap_b = out1.split()[1], res[0][1].split()[1]
        snap = os.path.dirname(os.path.dirname(snap_b))  # <cache>/<ref>/<sha>
        check(
            snap_a != snap_b
            and os.path.basename(os.path.dirname(snap)) == "main"
            and not os.path.exists(os.path.join(snap, ".git")),
            f"each commit is its own snapshot under the ref's dir, not a git checkout: {snap}",
        )

        # Refs a sanitised name would merge stay apart.
        env = env_for(base, os.path.join(base, "cache-keys"))
        res = run_all([([W["fidelity"]], {"ORG_TOOLS_REF": r}) for r in ("rel/v1", "rel_v1")], env)
        outs = [o.split()[0] if o else e.strip() for _, o, e in res]
        dirs = sorted(os.listdir(os.path.join(base, "cache-keys/swarm-routing/checkouts/github")))
        check(
            outs == ["SLASH", "UNDER"] and len(dirs) == 2,
            f"rel/v1 and rel_v1 run their own commits from two dirs: {outs} {dirs}",
        )

        # Without flock, runs share nothing until a snapshot is finished (#125).
        plain = no_flock_path(base, "bin-private")

        def cache_dir(name):
            """(cache, its dir of the ref main)"""
            cache = os.path.join(base, "cache-" + name)
            return cache, os.path.join(cache, "swarm-routing/checkouts/github/main")

        def temps(ref_dir):
            return [n for n in os.listdir(ref_dir) if n.startswith(".tmp.")]

        def run(cache, **kw):
            p = start(env_for(base, cache, plain), **kw)
            try:
                out, err = p.communicate(timeout=20)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                out, err = p.communicate()
            return p.returncode, out, err.strip()

        # One run is stopped right before it publishes; another publishes the same
        # commit meanwhile. The first then uses that snapshot.
        cache, ref_dir = cache_dir("publish")
        path, d = pause_path(base, "publish", plain, "mv", "*/.tmp.*/[0-9a-f]*[0-9a-f]")
        slow = start(env_for(base, cache, path))
        at = wait_for(lambda: os.path.exists(os.path.join(d, "at")))
        rc, out, err = run(cache)
        snap = os.path.dirname(os.path.dirname(out.split()[1])) if out else ref_dir
        inode, before = os.stat(snap).st_ino, sorted(os.listdir(snap))
        open(os.path.join(d, "go"), "w").close()
        out_s, err_s = slow.communicate(timeout=60)
        check(
            at and rc == slow.returncode == 0 and out.startswith("B ") and out_s == out,
            f"without flock, two runs that publish one commit both use it: {err!r} {err_s!r}",
        )
        check(
            (os.stat(snap).st_ino, sorted(os.listdir(snap))) == (inode, before)
            and not temps(ref_dir),
            f"without flock, the published snapshot is left as it was: {before} {temps(ref_dir)}",
        )

        # A run killed in its fetch blocks nobody; what it left goes after 7 days.
        cache, ref_dir = cache_dir("killed")
        path, d = pause_path(base, "killed", plain, "git", "fetch")
        p = start(env_for(base, cache, path))
        at = wait_for(lambda: os.path.exists(os.path.join(d, "at")))
        os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        left = temps(ref_dir)
        rc, out, err = run(cache)
        kept = temps(ref_dir)
        old = time.time() - 9 * 86400
        unused = os.path.join(ref_dir, "0" * 40)  # a snapshot of another commit
        os.makedirs(unused)
        for n in [*left, unused]:
            os.utime(os.path.join(ref_dir, n), (old, old))
        rc2, _, _ = run(cache)
        check(
            at and len(left) == 1 and rc == rc2 == 0 and out.startswith("B "),
            f"without flock, a killed run blocks nobody: {err!r}",
        )
        check(
            kept == left and not temps(ref_dir) and os.path.isdir(unused),
            f"without flock, a killed run's files go once 7 days old, a snapshot stays: {left} {temps(ref_dir)}",
        )

        # The lock.d of an older version of the block, dead, live or with no pid, is
        # neither waited on nor touched.
        dead = subprocess.Popen(["true"])
        dead.wait()
        for label, pid in (("dead", dead.pid), ("live", os.getpid()), ("no", None)):
            cache, ref_dir = cache_dir("lock-" + label)
            lock = os.path.join(ref_dir, "lock.d")
            os.makedirs(lock)
            if pid:
                with open(os.path.join(lock, "pid"), "w") as f:
                    f.write(f"{pid}\n")
            rc, out, err = run(cache)
            check(
                rc == 0 and out.startswith("B ") and os.listdir(lock) == ["pid"] * bool(pid),
                f"without flock, an older version's lock with {label} pid is ignored: {err!r}",
            )

        # A run that cannot write stops, and the next one runs.
        def no_writes():
            signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
            hard = resource.getrlimit(resource.RLIMIT_FSIZE)[1]
            resource.setrlimit(resource.RLIMIT_FSIZE, (0, hard))

        cache, _ = cache_dir("full")
        first, then = run(cache, preexec_fn=no_writes), run(cache)
        check(
            first[0] > 0 and then[0] == 0,
            f"without flock, a run whose writes fail blocks nobody: {first[0]} {then[0]}",
        )

        # token-audit installed alone: offline falls back to the last snapshot.
        alone = os.path.join(base, "installed/token-audit/scripts")
        os.makedirs(alone)
        shutil.copy(os.path.join(ROOT, "skills/token-audit/scripts/token-audit"), alone)
        ta = os.path.join(alone, "token-audit")
        env = env_for(base, os.path.join(base, "cache-ta"))
        r1 = subprocess.run([ta], env=env, capture_output=True, text=True)
        check(
            r1.returncode == 0 and r1.stdout.startswith("A "),
            f"token-audit installed alone fetches its tool: {r1.stdout.strip()!r} {r1.stderr.strip()}",
        )
        env["SWARM_ROUTING_GIT"] = "file://" + base + "/nowhere"
        r2 = subprocess.run([ta], env=env, capture_output=True, text=True)
        check(
            r2.returncode == 0 and r2.stdout.startswith("A ") and "could not refresh" in r2.stderr,
            f"token-audit offline uses its last snapshot and says so: {r2.stderr.strip()!r}",
        )
        r2 = subprocess.run([ta], env={**env, "PATH": plain}, capture_output=True, text=True)
        check(
            r2.returncode == 0 and r2.stdout.startswith("A ") and "could not refresh" in r2.stderr,
            f"token-audit offline without flock does the same: {r2.stderr.strip()!r}",
        )
        # Offline with the last snapshot gone: an error, and nothing in its place.
        snap = os.path.dirname(os.path.dirname(r1.stdout.split()[1]))
        for label, path in (("flock", env["PATH"]), ("no flock", plain)):
            shutil.rmtree(snap, ignore_errors=True)
            e = {**env, "PATH": path}
            r4 = subprocess.run([ta], env=e, capture_output=True, text=True)
            gone = not os.path.lexists(snap)
            if not gone and not os.path.isdir(snap):
                os.remove(snap)
            check(
                r4.returncode != 0 and gone,
                f"{label}: offline with the last snapshot gone fails and creates no file: {gone}",
            )
        env["XDG_CACHE_HOME"] = os.path.join(base, "cache-race")
        r3 = subprocess.run([W["fidelity"]], env=env, capture_output=True, text=True)
        check(r3.returncode != 0, "an org-tools wrapper fails when the fetch fails")
    finally:
        shutil.rmtree(base, ignore_errors=True)
    print(f"test_wrapper_cache: {failed} failure(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
