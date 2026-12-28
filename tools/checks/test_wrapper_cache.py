#!/usr/bin/env python3
# Copyright (c) 2026 Daniel Joppi (https://github.com/swarm-routing)
# SPDX-License-Identifier: MIT OR GPL-2.0-only
"""Self-test for the cached-checkout block every skills/*/scripts/* wrapper
carries: the wrappers run against local bare repositories (SWARM_ROUTING_GIT)
with two refs, concurrently, and a tool that is running keeps its files while
another session moves the same ref. Needs git, tar and bash; no network.

Cases:
  - four wrappers start at once on an empty cache (with flock, and again with
    no flock on PATH, the mkdir lock): all succeed, each ref in its own dir;
  - a tool started on `main` keeps reading the commit it started from while a
    second wrapper fetches a newer `main` and runs it, and a third runs `other`;
  - the snapshot is not a git checkout and lives in a per-ref directory;
  - refs that differ only in a character a directory name cannot hold
    (rel/v1, rel_v1) get two directories;
  - without flock, a lock left by a killed run (its pid gone) is taken over;
  - without flock, a lock with no pid file (a run killed between mkdir and
    writing its pid) is taken over once untouched for over a minute, and a
    fresh one is waited on (#192);
  - without flock, two waiters on one abandoned lock (a dead pid, or no pid): the
    one stopped between its checks and its takeover never touches the lock the
    other took meanwhile, and waits for it (#125);
  - without flock, a run killed after taking over a lock is taken over in turn;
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
        "seq",
        "grep",
        "od",
        "sh",
        "kill",
        "sleep",
        "rm",
        "rmdir",
        "mv",
        "ln",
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


def read(path):
    try:
        with open(path) as f:
            return f.read()
    except OSError:
        return ""


def start(env):
    return subprocess.Popen(
        [W["fidelity"]],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )


def abandoned_lock(cache, pid):
    """A lock.d as a killed run leaves it: with its dead pid, or (pid None) with
    no pid and untouched for ten minutes."""
    lock = os.path.join(cache, "swarm-routing/checkouts/github/main/lock.d")
    os.makedirs(lock)
    if pid is None:
        old = time.time() - 600
        os.utime(lock, (old, old))
    else:
        with open(os.path.join(lock, "pid"), "w") as f:
            f.write(f"{pid}\n")
    return lock


def check_two_waiters(base, plain, label, pid):
    """Two waiters find the same abandoned lock. The slow one is stopped after
    its checks, right before it acts on the lock; the fast one takes the lock and
    is stopped inside its fetch. The slow one then goes on: it must wait. Its next
    step shows which it did: it sleeps before another try, or it fetches."""
    name = "two-" + label.replace(" ", "-")
    cache = os.path.join(base, "cache-" + name)
    lock = abandoned_lock(cache, pid)
    # the step that acts on the lock: `rm -rf .../lock.d` or a link into lock.d
    slow_path, slow = pause_path(base, name + "-slow", plain, "rm", "*/lock.d")
    slow_path, _ = pause_path(base, name + "-slow", plain, "ln", "*/lock.d/*")
    marks = []
    for cmd, pattern in (("sleep", "1"), ("git", "fetch")):  # noted, not stopped
        slow_path, d = pause_path(base, f"{name}-slow-{cmd}", slow_path, cmd, pattern)
        open(os.path.join(d, "go"), "w").close()
        marks.append(os.path.join(d, "at"))
    fast_path, fast = pause_path(base, name + "-fast", plain, "git", "fetch")
    a = b = None
    try:
        b = start(env_for(base, cache, slow_path))
        at_b = wait_for(lambda: os.path.exists(os.path.join(slow, "at")))
        a = start(env_for(base, cache, fast_path))
        at_a = wait_for(lambda: os.path.exists(os.path.join(fast, "at")))
        owner = read(os.path.join(lock, "pid"))
        open(os.path.join(slow, "go"), "w").close()
        wait_for(lambda: any(map(os.path.exists, marks)))
        slept, fetched = map(os.path.exists, marks)
        held = slept and not fetched and owner and read(os.path.join(lock, "pid")) == owner
        open(os.path.join(fast, "go"), "w").close()
        out_a, err_a = a.communicate(timeout=60)
        out_b, err_b = b.communicate(timeout=60)
        check(
            at_b and at_a and held,
            f"without flock, two waiters on a lock with {label}: the slow one waits for"
            f" the fast one, whose lock it leaves alone: {at_b} {at_a} {held}",
        )
        check(
            a.returncode == b.returncode == 0
            and out_a.startswith("B ")
            and out_b.startswith("B ")
            and not os.path.exists(lock),
            f"without flock, two waiters on a lock with {label}: both end well and the lock"
            f" is gone: {err_a.strip()!r} {err_b.strip()!r}",
        )
    finally:
        for p in (a, b):
            if p and p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
                p.communicate()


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
            ],
        )
        remote(base, "skills", ["tools/token-audit/token_audit.py"])

        for label, path in (("flock", None), ("mkdir lock (no flock)", no_flock_path(base))):
            cache = os.path.join(base, "cache-" + label.split()[0])
            env = env_for(base, cache, path)
            res = run_all(
                [
                    ([W["fidelity"]], {}),
                    ([W["org-tool"], "fidelity"], {}),
                    ([W["lit-search"]], {"ORG_TOOLS_REF": "other"}),
                    ([W["org-sync"]], {"ORG_SYNC_REF": "other"}),
                ],
                env,
            )
            outs = [o.split()[0] if o else "" for _, o, _ in res]
            check(
                all(rc == 0 for rc, _, _ in res) and outs == ["A", "A", "OTHER", "OTHER"],
                f"{label}: four wrappers at once on an empty cache, two refs: {outs}"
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

        # Without flock, a lock whose process is gone is taken over.
        cache = os.path.join(base, "cache-stale")
        dead = subprocess.Popen(["true"])
        dead.wait()
        lock = os.path.join(cache, "swarm-routing/checkouts/github/main/lock.d")
        os.makedirs(lock)
        with open(os.path.join(lock, "pid"), "w") as f:
            f.write(f"{dead.pid}\n")
        t0 = time.time()
        r = subprocess.run(
            [W["fidelity"]],
            env=env_for(base, cache, no_flock_path(base, "bin-stale")),
            capture_output=True,
            text=True,
            timeout=120,
        )
        check(
            r.returncode == 0
            and r.stdout.startswith("B ")
            and "taking over the lock left by process" in r.stderr
            and not os.path.exists(lock)
            and time.time() - t0 < 60,
            f"without flock, a lock left by a killed run is taken over: {r.stderr.strip()!r}",
        )

        # Without flock, a lock with no pid file: taken over once untouched for
        # over a minute (a run killed between mkdir and its pid), waited on while
        # fresh (an owner about to write its pid).
        cache = os.path.join(base, "cache-nopid")
        lock = os.path.join(cache, "swarm-routing/checkouts/github/main/lock.d")
        os.makedirs(lock)
        old = time.time() - 600
        os.utime(lock, (old, old))
        nopid_path = no_flock_path(base, "bin-nopid")
        t0 = time.time()
        r = subprocess.run(
            [W["fidelity"]],
            env=env_for(base, cache, nopid_path),
            capture_output=True,
            text=True,
            timeout=120,
        )
        check(
            r.returncode == 0
            and r.stdout.startswith("B ")
            and "taking over a lock with no pid" in r.stderr
            and not os.path.exists(lock)
            and time.time() - t0 < 60,
            f"without flock, an old lock with no pid is taken over: {r.stderr.strip()!r}",
        )
        os.makedirs(lock)
        waiter = subprocess.Popen(
            [W["fidelity"]],
            env=env_for(base, cache, nopid_path),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        time.sleep(4)
        waiting = waiter.poll() is None and os.path.isdir(lock)
        os.killpg(waiter.pid, signal.SIGKILL)
        _, err = waiter.communicate(timeout=30)
        check(
            waiting and "taking over" not in err,
            f"without flock, a fresh lock with no pid is waited on: {err.strip()!r}",
        )
        os.rmdir(lock)

        # Two waiters on one abandoned lock (#125).
        check_two_waiters(base, nopid_path, "a dead pid", dead.pid)
        check_two_waiters(base, nopid_path, "no pid", None)

        # A run killed after it took over an abandoned lock is taken over in turn.
        cache = os.path.join(base, "cache-chain")
        lock = abandoned_lock(cache, dead.pid)
        path, d = pause_path(base, "chain", nopid_path, "git", "fetch")
        p = start(env_for(base, cache, path))
        at = wait_for(lambda: os.path.exists(os.path.join(d, "at")))
        os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        left = os.path.isdir(lock)
        r = subprocess.run(
            [W["fidelity"]],
            env=env_for(base, cache, nopid_path),
            capture_output=True,
            text=True,
            timeout=60,
        )
        check(
            at and left and r.returncode == 0 and not os.path.exists(lock),
            f"without flock, a lock whose second owner was killed is taken over: {r.stderr.strip()!r}",
        )

        # A run stopped by a signal inside its fetch leaves no lock and no files.
        cache = os.path.join(base, "cache-term")
        ref_dir = os.path.join(cache, "swarm-routing/checkouts/github/main")
        path, d = pause_path(base, "term", nopid_path, "git", "fetch")
        p = start(env_for(base, cache, path))
        at = wait_for(lambda: os.path.exists(os.path.join(d, "at")))
        os.killpg(p.pid, signal.SIGTERM)
        p.communicate(timeout=30)

        def left_over():
            return [n for n in os.listdir(ref_dir) if n == "lock.d" or n.startswith(".tmp.")]

        wait_for(lambda: not left_over(), 10)
        check(
            at and p.returncode != 0 and not left_over(),
            f"without flock, a run stopped by SIGTERM cleans up: {left_over()}",
        )

        # The lock's chain names the pid this run has now (pids are reused).
        cache = os.path.join(base, "cache-reuse")
        lock = abandoned_lock(cache, dead.pid)
        ends = [subprocess.Popen(["true"]) for _ in range(2)]
        for p in ends:
            p.wait()
        mine, last = (p.pid for p in ends)
        for heir, pid in (("none", mine), (mine, last)):
            with open(os.path.join(lock, f"heir.{heir}"), "w") as f:
                f.write(f"{pid}\n")
        d = os.path.join(base, "reuse")
        os.makedirs(d)
        with open(os.path.join(d, "sh"), "w") as f:
            f.write(f"#!/usr/bin/env bash\necho {mine}\n")  # the block asks sh for its pid
        os.chmod(os.path.join(d, "sh"), 0o755)
        p = start(env_for(base, cache, d + os.pathsep + nopid_path))
        try:
            _, err = p.communicate(timeout=20)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            _, err = p.communicate()
        check(
            p.returncode == 0 and not os.path.exists(lock),
            f"without flock, an abandoned chain that names our own pid is taken over: {err.strip()!r}",
        )

        # errexit inside the command substitution (as in POSIX mode): a lock whose
        # chain already has its start is still taken over.
        cache = os.path.join(base, "cache-errexit")
        lock = abandoned_lock(cache, dead.pid)
        with open(os.path.join(lock, "heir.none"), "w") as f:
            f.write(f"{dead.pid}-abcdef\n")
        p = start(env_for(base, cache, nopid_path, POSIXLY_CORRECT="1"))
        _, err = p.communicate(timeout=60)
        check(
            p.returncode == 0 and not os.path.exists(lock),
            f"without flock, with errexit inherited, a lock is taken over: {err.strip()!r}",
        )

        # A run that cannot write its owner file leaves nothing in the next one's way.
        def no_writes():
            signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
            resource.setrlimit(resource.RLIMIT_FSIZE, (0, resource.RLIM_INFINITY))

        cache = os.path.join(base, "cache-full")
        env = env_for(base, cache, nopid_path)
        codes = []
        for limit in (no_writes, None):
            p = subprocess.Popen(
                [W["fidelity"]],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                start_new_session=True,
                preexec_fn=limit,
            )
            try:
                _, err = p.communicate(timeout=8)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                _, err = p.communicate()
            codes.append(p.returncode)
        check(
            codes[0] > 0 and codes[1] == 0,
            f"without flock, a run whose writes fail stops, and the next one runs: {codes} {err.strip()!r}",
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
        env["XDG_CACHE_HOME"] = os.path.join(base, "cache-race")
        r3 = subprocess.run([W["fidelity"]], env=env, capture_output=True, text=True)
        check(r3.returncode != 0, "an org-tools wrapper fails when the fetch fails")
    finally:
        shutil.rmtree(base, ignore_errors=True)
    print(f"test_wrapper_cache: {failed} failure(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
