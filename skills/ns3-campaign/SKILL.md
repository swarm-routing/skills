---
name: ns3-campaign
description: "Run a committed multi-protocol ns-3 benchmark campaign end to end with swarm-routing/sim-tools' ns3-campaign driver: validate and cost the plan, build the campaign image, dispatch the cells under the cap, resume or recover a campaign another session started, collect the run into swarm-routing/benchmarks, print the paired verdicts. Use whenever someone asks to run, continue, check on, collect or report a campaign or a plan in campaigns/*.toml, asks why `dispatch` stopped or `collect` said `not collected`, or wants a benchmark number for two or more protocols on the same seeds. Script first: the driver refuses what may not run and computes every verdict; you never dispatch a cell by hand, edit a result or read a number by eye."
license: MIT OR GPL-2.0-only
compatibility: Needs git, python3 3.11+ and network access to github.com (scripts/ns3-campaign clones swarm-routing/sim-tools). plan, build, dispatch, recover, status and collect need gh, or a token with --dispatcher rest. The data PR needs a swarm-routing/benchmarks checkout.
metadata:
  author: swarm-routing
  repository: https://github.com/swarm-routing/skills
---

# ns3-campaign

A campaign runs several protocols on the same seeds, in one image built once
from pinned commits, and pairs them seed by seed. The plan, a TOML file under
sim-tools `campaigns/`, is the pre-registration: it says what will run and
what is compared before anything has run. The driver holds the rules; this
skill holds the order and what to do when the driver stops.

```bash
SKILL="${CLAUDE_PLUGIN_ROOT}/skills/ns3-campaign"   # as the Claude Code plugin
# installed with skills.sh (npx skills add): SKILL=<the directory this SKILL.md is in>
C="$SKILL/scripts/ns3-campaign"    # C COMMAND PLAN ...
P=campaigns/<name>.toml
```

Run every command from the root of the sim-tools checkout that holds the plan
(`build` accepts only the path `campaigns/<name>.toml`), always from the same
directory: the state is in `.campaign/<name>/` below it (`--work` moves it).
`SIM_TOOLS_DIR=$PWD` runs the checkout's own driver instead of `main`'s.
Where `gh api` is not allowed or not installed but a token is, set
`NS3_CAMPAIGN_DISPATCHER=rest`; that is the driver's own second transport, not
a way round a refused command.

## Before anything is sent

`build` and `dispatch` spend the org's runner time. These hold for every
campaign:

- **A yes and a budget first.** `build` and `dispatch` need the maintainer's
  (or the coordinating session's) yes for this campaign and a budget in
  runner-minutes. Without both, stop after `plan`, report its cost estimate
  and ask. A question about a campaign needs `validate`, `plan` and `status`
  only. A yes for one campaign does not cover another, nor a second round.
- **The guards are not yours to lift.** Never raise a budget, and never pass
  `--yes-over-budget` or `--yes-over-limit` unless the maintainer (or the
  coordinator) named that flag for this campaign.
- **Never `dispatch --wait`.** It sleeps at the cap until the session's command
  limit kills it. Plain `dispatch` exits at the cap; run it again later.
- **Never kill a running `dispatch`.** It logs a cell only after GitHub shows
  the new run, so a kill in between leaves a run that no log names, and the
  next `dispatch` sends that cell twice. Start it in the background with a
  long time limit. If one was killed, see "Taking over a campaign".
- **One cell first** after a change to `campaign-image.yml`,
  `campaign-cell.yml` or the driver since the last campaign that ran: step 3.
- **Stop when a control does not match.** Where the campaign names a control
  (a cell or an arm that has to repeat a recorded result), compare it by
  script as soon as it is in. If it differs, send no more cells and give no
  verdict: report both values.

A plan with a `generation` key is a change test in a protocol repository. The
same commands work, with their own rules in the docstring of sim-tools
`python/ns3_tool/change_plan.py`; read it first.

## 1. The plan

```bash
"$C" validate "$P"                 # the rules: >= 20 seeds, pinned commits, a reference arm
"$C" plan "$P"                     # the image, every cell's command, the cost and the step limit
```

`invalid plan: …` ends the campaign until its author changes the plan. Report
the line. Do not raise the seeds, drop an arm or edit a cell yourself to get
past it, and do not run fewer seeds by another route "for a first look": the
plan is what the author committed to, and fewer than 20 seeds is not evidence
(org rule 6).

The plan must be on `main` of sim-tools before `build`, which reads it there
(`--ref` names another branch, for a plan still under review). A plan changed
after its first cell ran is a new campaign with a new name.

## 2. The image

```bash
"$C" build "$P"                    # dispatches campaign-image.yml and waits
```

Note the printed image digest and tag in the campaign's issue. The registry
drops an image 2 days after its first build unless a committed file pins it,
so dispatch and open the data PR within that time.

## 3. The cells

```bash
"$C" dispatch "$P" --budget-minutes <budget>    # sends cells up to the cap, then exits
"$C" status --brief "$P"           # only the labels that have not succeeded
```

The budget guard prices only the cells still to send. On a later call, pass
what is left of the approved budget, not the whole of it.

For one cell first, add `--cap 1`: it sends one cell when no other campaign
cell is queued or running. Wait for it to succeed and read its `##PROV##`
line (image, module commits) in the run's log or artifact before the rest.

`cap N reached; … run again later` is normal: run the same `dispatch` again
later until it says `all N job(s) dispatched`. It skips every label in
`runs.tsv` and reuses a cell that already ran with the same key, so running it
again never sends a cell twice. Look at `status --brief` every 60 to 90
minutes rather than polling. The cap leaves runners for the org's pull
requests; do not raise it to go faster.

**Taking over a campaign.** Look before dispatching: a second copy of a cell
wastes hours of runner time.

- `.campaign/<name>/` has a `state.json`: carry on with `status`, `dispatch`.
- It is empty or missing, and the campaign was started elsewhere: `"$C"
  recover "$P"` rebuilds it from GitHub. `still queued or running` means it
  wrote nothing: run it again when those runs end. Never `build` or
  `dispatch` in its place.
- A `dispatch` was killed: compare the campaign's runs on GitHub (each is
  titled `<name>/<label>`) with `runs.tsv`. If a run is missing there, let the
  runs end, then `recover` into a new `--work` directory and go on with that
  one.

**When it stops:**

| The driver says | Do |
|---|---|
| `dispatch refused: … over the step-limit margin`, or the budget | report the lines; re-cutting `blocks`, a larger budget or a `--yes-over-…` flag is the maintainer's decision; `no estimate (unknown cost)` counts as over |
| the image `is gone from the registry` | report it; a rebuild needs a new `--work` directory and runs every cell again |
| `reuse: …` (a mismatch) | report it; `--no-reuse` hides a finding |
| `status` shows `failure`, `cancelled` or `timed_out` | read that run's log for the reason, then send that cell again as below |

To send one failed cell again, note its old run id and reason for the report,
delete only that label's line from `.campaign/<name>/runs.tsv`, and run
`dispatch` within the budget that is left. A cell that fails twice for the same reason is a finding: open an
issue (an ns-3 bug: the `rcapa` skill) and stop. Never leave a failed cell out
of the report.

## 4. The run directory

```bash
"$C" collect "$P" --out <benchmarks checkout>/runs    # runs/<date>-<name>/
```

It checks every cell before it writes anything: the campaign's image, the
plan's commits, the whole seed block for every arm. `not collected:` lists
what failed, and nothing was written:

- `not dispatched`, `is in_progress`: go back to step 3.
- `is failure`, `lacks seeds …`: that cell failed; send it again (step 3).
- `ran …, not the campaign image`, `has modules …, the plan …`, `##PROV##
  key=…`: the cell ran something else than the plan. Its numbers do not belong
  to this campaign. Report the label, the run id and both values, and find out
  how that run got into `runs.tsv` before anything is sent again.

Never edit a `results.txt`, a `##PROV##` line, `state.json`'s image or the plan
to make `collect` pass, and never write the run directory by hand.

Then check it in the benchmarks checkout, on a branch from its `main`. The
parentheses keep your shell in the sim-tools checkout, where step 5 runs:

```bash
( cd <benchmarks checkout> &&
  make ns3-lock &&                                             # the image lock the check reads
  python3 -I tools/validate_run.py check runs/<date>-<name> && # must print OK
  python3 -I tools/validate_run.py immutable --base origin/main )
```

One run per pull request, its files unchanged after `collect`. A merged run is
never edited: a correction is a new run that names the one it supersedes.

## 5. The verdicts

```bash
"$C" verdicts "$P" --dir <benchmarks checkout>/runs/<date>-<name>
```

Post its standard output in the campaign's issue as printed, in a code block,
with the run directory and the data PR. Every line is one arm minus the
reference, paired per seed. Say what a line says and no more: do not compare
two arms that no line pairs, do not call a difference better or worse when the
line gives it as noise, and leave the cost lines (standard error) out of the
verdict; they depend on the runner. A cell printed as `missing` or `no paired
##RUN## rows` goes into the report as that.

## Report

```
campaign: <name> · plan <commit> · image <tag>@<digest>
approved: <by whom, budget> · estimated <min> · left <min>
cells: <n> of <N> succeeded · reused <n> · sent again <label: old run -> new run, reason>
run: runs/<date>-<name> · validate_run <OK|line> · data PR #N
verdicts: <the lines as printed, or why there are none>
```
