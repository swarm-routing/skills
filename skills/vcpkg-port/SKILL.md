---
name: vcpkg-port
description: "Repair or add a port in swarm-routing/vcpkg-registry, the org's vcpkg registry of its released C++ libraries: find out why a release's port was not bumped and get the bump in, shepherd the bot's port PR, record a port change at the same release (port-version), prepare a library's first port, repair a versions/ database that `check` or x-ci-verify-versions refuses, and pin a port in a consumer. Use whenever a `[vcpkg] <repo> <tag>: port not bumped` ticket is open, a release's `vcpkg` job failed, a `bot/vcpkg-*` PR stalls, vcpkg installs an old version of an org library, a portfile or versions/ file changes, or someone asks which version of a port is published. Script first: the registry's port_bump.py computes every SHA512, version and git-tree; you never type one."
license: MIT OR GPL-2.0-only
compatibility: Needs git, python3 3.10+, network access to github.com and a checkout of swarm-routing/vcpkg-registry (scripts/org-tool fetches the scripts, not the checkout). `bump` also reads the library's repository through the GitHub API. gh for reading PRs and runs.
metadata:
  author: swarm-routing
  repository: https://github.com/swarm-routing/skills
---

# vcpkg-port

A port is a recipe for one published release: `ports/<port>/portfile.cmake`
names the release asset and its SHA512, `vcpkg.json` the version,
`versions/<c>-/<port>.json` the git-tree of the recipe at each version, and
`versions/baseline.json` the version consumers get. The registry's
`tools/port_bump.py` computes all four from the release and from git. A typed
hash is the one way to get this wrong, so you never write one.

```bash
SKILL="${CLAUDE_PLUGIN_ROOT}/skills/vcpkg-port"   # as the Claude Code plugin
# installed with skills.sh (npx skills add): SKILL=<the directory this SKILL.md is in>
T="$SKILL/scripts/org-tool"    # T port-bump|release-check ...
```

Run `port-bump` from the root of a registry checkout: it works on the current
directory. `VCPKG_REGISTRY_DIR` and `ORG_TOOLS_DIR` point the wrapper at local
checkouts of swarm-routing/vcpkg-registry and swarm-routing/.github.

## 1. Read the state

```bash
"$T" port-bump status [--port <port>]                                 # every port: its version here, the newest release
"$T" port-bump check                                                  # versions/ matches ports/, in this checkout
"$T" release-check after swarm-routing/<library> --tag vX.Y.Z         # one release: read its `vcpkg:` lines
gh api "repos/swarm-routing/vcpkg-registry/pulls?state=open&per_page=100" \
    --jq '.[] | "#\(.number) \(.head.ref) \(.title)"'                 # is a bump already open?
```

`status` compares this checkout's baseline, so run it on an up-to-date `main`.
It reads the release tags with git and works where `release-check` may not read
the library's API (`access to this repository is not enabled`).

| What it shows | Next |
|---|---|
| `current`, or `vcpkg: <port> X.Y.Z is the registry baseline` | nothing to do |
| `behind` | `status` reads tags: check that the newer one has its release, then the open PRs, then step 2 or 3 |
| `not checked` | its release is not on GitHub: say so in the report, never infer the released version |
| `unknown (...)` | its tags could not be read, or do not reach the baseline: report the reason, do not call the port current |
| a `bot/vcpkg-<repo>` PR, or another open PR that names the port and version | step 2: shepherd it |
| `no bot/vcpkg-<repo> PR`, or an open `[vcpkg] <repo> <tag>: port not bumped` ticket in swarm-routing/.github | step 3 |
| `no <port> in versions/baseline.json` | no `ports/<port>/` either: step 4; else `check` fails too: step 5 |
| `check` prints FAIL | step 5 |

## 2. A bump PR is open: shepherd it

Shepherd it with the `pr-shepherd` skill: its CI, its threads, the merge
queue (auto-merge is normally on already). Never open a second bump beside it
and never push to a `bot/*` branch: the release job rebuilds and force-pushes
it.

## 3. A missed bump

The library's release is published and stays so; only its port is missing.

1. **Read why.** In the library's release run, read the log of the `vcpkg`
   job (`.../actions/runs/<id>/jobs`, then the job's log).
2. **Fix the cause, then re-run that job.** This is the first choice: it runs
   the same script with a token that may read the library and open the PR.

   | The log says | Do |
   |---|---|
   | a rate limit, a timeout, a download that failed once | re-run the failed job |
   | `no bot token` | the secrets are the maintainer's: report it, or go to 3 |
   | `its sha256 is not the one the release lists`, or no SHA256SUMS | stop and report: the release's assets do not agree. Never re-hash to make it pass |
   | `cannot download` with a 404 | the portfile names an asset or repository that was renamed: a PR to the registry corrects its `URLS` line, with 3 in the same PR |

   ```bash
   gh api -X POST repos/swarm-routing/<library>/actions/runs/<id>/rerun-failed-jobs
   ```

   Re-run it only when the user asked for the repair, and only the failed
   jobs: a re-run of all of them publishes again. The command covers every
   failed job of the run: when another than `vcpkg` failed too, name it and
   get the maintainer's yes first.
3. **By hand, when the job cannot do it** and the user asked for the bump.
   From a registry branch off `origin/main` (`claude/<port>-X.Y.Z`):

   ```bash
   "$T" port-bump bump --port <port> --tag vX.Y.Z
   "$T" port-bump check --base origin/main      # must end in 0 problem(s)
   git status --short                           # ports/<port>/ and versions/ only
   ```

   Then `make check`, the open PRs once more (step 1), and one PR,
   `feat(ports): <port> X.Y.Z`. The registry's CI installs every port and
   builds a consumer.

`bump` reads the library's GitHub description. In a session that may not read
that repository's API it stops with `cannot read ... description: HTTP Error
403` and has written nothing. Then the re-run is the way; do not fill in the
files yourself.

## 4. A library's first port

A first release needs a template in the registry and an installable library:

1. The library's `core/CMakeLists.txt` has the option `<NAME>_CORE_INSTALL`,
   which installs `<name>-core` as a CMake package, with
   `find_dependency(swarm-core)` where it builds on swarm-core. Check it in
   the library, at the commit to be released.
2. The library's release workflow names the port: `vcpkg-ports: <port>`.
3. `templates/<port>/` in the registry: `portfile.cmake` with its `URLS` and
   `SHA512` lines, `vcpkg.json`, `usage`. Start from the port of a library of
   the same kind (`ports/ara-core` for a protocol core). The SHA512 is a
   placeholder (`0`) that `bump` replaces. `"$T" port-bump check` reads
   templates too.

At the release the same `bump` moves `templates/<port>/` into `ports/`. Never
create `ports/<port>/` yourself, and never cut a release to get a port
(`release` skill: on the maintainer's request only).

## 5. `check` fails, or a port changes at the same release

A recipe that changes without a new release (a build option, a patch) gets
the next **port-version**. A published entry in `versions/` never changes:
consumers resolve it.

```bash
git status --short                              # must be empty: the restore below overwrites, so commit first
git fetch origin main && git merge origin/main  # other ports' recipes and entries move together
"$T" port-bump check --base origin/main         # names every published entry that was edited by hand
git checkout origin/main -- versions/<c>-/<port>.json   # take this port's published entries back first
"$T" port-bump revise --port <port>             # the next port-version, its git-tree from git
"$T" port-bump check --base origin/main         # must end in 0 problem(s)
git diff origin/main -- versions/               # must only add an entry, and move the baseline
```

Restore first: `revise` adds an entry on top and leaves the older ones alone,
and only `check --base origin/main` sees a wrong older one; plain `check`
does not. If the branch also holds a bump to a new release, run that `bump`
again after the restore instead of `revise`. A bad entry that is already on
`main` is not repaired by editing it: report it.

## 6. Pin a port in a consumer

A repository of the org takes swarm-core as swarm-routing/.github CONTRIBUTING
"Dependencies" says, and the `dependency-bump` skill moves it. A project
outside the org names the registry in `vcpkg-configuration.json` with a
`baseline` (a commit of the registry's `main`) and pins the version with
`overrides` in `vcpkg.json`. Before a library's 1.0 any minor may break its
API, and `version>=` is only a minimum. The registry's README has both files.

## Rules

- Never type a version, SHA512 or git-tree, and never edit `versions/`:
  `bump` and `revise` write them, `check` proves them.
- Never push to a `bot/*` branch or open a second bump of the same port.
- Never drop a triplet, a test or a check in the registry to get a port in.
- A port that worked in a published version and broke in a later one is a
  regression: the `rcapa` skill first, before the investigation.

## Report

```
<port>: registry <X.Y.Z#P> (released <vX.Y.Z>) · check <ok | N problems>
cause: <what the vcpkg job's log says | n/a>
action: <none | shepherding #N | re-run of run <id> | bump PR #N | revise PR #N>
```
