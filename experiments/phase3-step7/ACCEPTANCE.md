# Phase 3, step 7: the checks on a pull request of another package

Written on 2026-12-11, before the code. If an expectation below turns out
to be wrong, the report says so. It is not changed here after the fact.

## Why

The workflow has only checked pull requests of this repository, a small
package with almost nothing to build. Whether it holds up for a package
of the kind Phase 0 sampled is not known: how long a job takes when the
project is built once for each small change, whether the runner gives
the answers this machine gives, and whether the receipt still reads on
one screen. Nor can another repository use it as it is: the workflow
takes the tool, its scripts and the setup from the base branch of the
repository it runs in, which only this one has.

The owner chose the package and the way (decision 27):
`apple/swift-argument-parser`, in a copy that is a public repository of
the owner's and not a fork on GitHub, with pull requests that replay
merged pull requests of Phase 0's sample, and that calls a workflow of
this repository, pinned by commit.

## What is to be built

**A workflow another repository calls**, `.github/workflows/pull-request.yml`,
started only by `workflow_call`. It does what `telltale.yml` does, but
for the repository that calls it:

- The tool, its two scripts and the setup are of the commit of this
  repository that the caller names in its `uses:` line. The workflow
  reads that commit from the `job` context (`job.workflow_repository`
  and `job.workflow_sha`). If either is empty it ends with an error that
  says so, and does not run the checks with a tool of another commit.
- The configuration, `.github/telltale.json`, is read from the caller's
  base branch, by its name, as here. If the base branch has none, the
  checks run with no test arguments, as `checks.sh` already does for a
  path at which nothing is, and the run says so in a notice.
- The comment's last line names the tool by its commit and by this
  repository, and not as "of the base branch", which it is not there.
  The comment of this repository's own workflow keeps its line as it is.
- A pull request from a fork is not run, as here (decision 23).

**A workflow another repository calls to make its caches**,
`.github/workflows/caches-call.yml`, started only by `workflow_call`:
what `caches.yml` does, with the setup of the pinned commit. Caches are
kept for each repository, so the copy makes its own; a run of it is
started by hand (decision 24).

`telltale.yml` and `caches.yml`, which run for this repository, are not
changed. Neither are `action/setup/action.yml` and `checks.sh`, unless a
review finds they must be; `comment.sh` changes only by an argument for
the last line, whose old form stays the default. The code PR changes
these files and files under `experiments/phase3-step7/`, and no file
under `Sources/` or `Tests/`.

## The pull requests replayed

Chosen by a rule written before any telltale result on them exists:
from Phase 0's sample of `apple/swift-argument-parser`, the newest merged
pull request of each pair of kind and category that the sample has with
category A or C. That is five:

| Pull request | Kind | Phase 0's category | Phase 0's witnesses |
|---|---|---|---|
| 977 | feature | C | none |
| 966 | fix | A | 3, all Swift Testing tests |
| 964 | other | C | none |
| 911 | feature | A | 3, XCTest tests |
| 908 | fix | C | none |

The sample has no pull request of this package in category B, so a
change whose tests all pass without it is not seen in this step. Nor is
D, a control that failed.

In the copy, each replayed pull request has a base branch of its own:
the upstream base commit's files, with the copy's two calling workflows
and its configuration added in one commit. Its head is that branch with
the upstream pull request's change, base to merge, in one commit. So
the two share a base, and the change checked is the upstream one. How
much of the upstream history the copy keeps is the owner's to say before
it is made, and does not change what is checked. The copy's default
branch has the two calling workflows, for the caches.

Nothing written in the copy names an upstream pull request or issue as
`owner/repository#number` or by its URL, so that the copy adds nothing to
the upstream project's pages. This repository's files name them in
words, as above.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed.

**S1. The two new workflows are well formed.** They pass `actionlint`
(installed for the review, or run by the reviewer), and their shell
steps pass `shellcheck`. The reasons for any warning left are written
down.

**S2. This repository's own check still works.** The code PR's own run,
of `telltale.yml`, ends well and posts its comment with the last line as
before. `pull-request.yml` and `caches-call.yml` start no run here.

**S3. The answer on this machine, first.** With telltale of the commit
the copy will pin, built here, both checks are run on each of the five
pull requests, on a clean checkout of the copy's branches, before any of
them is run on GitHub. What each gives is kept: for fail-before its
verdict, its reason and the tests it names; for mutants each small
change's place, kind and verdict, and the counts. Its time is written
down. This is the reference for S6 and S7.

**S4. Phase 0's category and this machine's answer.** Written before S3
runs: category A is expected to give "tests fail without the change"
naming at least one of Phase 0's witnesses; category C, "not
determinable" because the tests do not build without the change. Phase
0 undid a change by another tool and read the tests' outcome another
way, so a difference is reported and explained, and does not by itself
fail S6 or S7. The count that agrees is given out of five.

**S5. The copy's caches.** One run of the copy's caches workflow, started
by hand on its default branch, ends well and makes the three caches;
telltale's key is the one this repository's caches have for the pinned
commit's contents. Each pull request's run after it makes nothing.

**S6. Fail-before on the runner gives this machine's answer**, for each
of the five: the same verdict, the same reason, the same tests named. n
of 5.

**S7. Mutants on the runner give this machine's answer**, for each of
the five: the same small changes, each with the same verdict, and the
same counts. A verdict that depends on time, such as a run cut short,
is named apart and does not count against this. n of 5.

**S8. The receipt names its tool.** Each comment in the copy ends with
the pinned commit and this repository's name, and the tool that ran is
that commit, as the run's log shows from `job.workflow_sha`.

**S9. A job's length, and the receipt's.** Each job's time, the time of
each check in it and the lines of each comment are written down. Bounds
for them are set in an addendum below, after S3 and before the first run
on GitHub, and S9 is judged on those. (Step 6's bounds were set before
the shape they judged was known, and could not say anything.)

**S10. Nothing private** in what is kept, in this repository and in the
copy.

## What decides

All pass: a package of Phase 0's kind is checked on GitHub as it is on
this machine, by a workflow another repository calls. The next step is
pull requests from forks (decision 23), which a public package needs.

A job runs out of its time, or S9 fails on time: the next step is to
limit what one job tries, before anything else is built on the trial.

S6 or S7 differs for a verdict that does not depend on time: say which,
and whether it is the runner or the tool. Nothing is built on the trial
until it is explained.

S4 differs: the report says how, and the owner decides whether it is a
fault of the tool. It does not stop the step.

The reusable workflow cannot read its own commit (S8): it is not run
with a tool of another commit. The step stops there, and the report puts
the other ways to the owner, such as the commit given as an input.

## Known beforehand, and not covered

- **Who can push to the copy can change the pin**, since the calling
  workflow is the pull request's own file. This is the limit the header
  of `telltale.yml` already states for this repository.
- **The runs here and in the copy are free of charge**: both are public.
- **The copy's own tests**, with traits or configurations its CI uses
  and `swift test` does not, are not looked at. `swift-argument-parser`
  has none that Phase 0 met.

## Written while the code was made, before any run

Nothing above is changed.

- **S1's one warning left.** `actionlint` 1.7.12 says the `job` context
  has no `workflow_repository` and no `workflow_sha`, four times, once
  for each use. GitHub's documentation of contexts lists both, and gives
  a reusable workflow that checks out its own source with them, as these
  two do. The version of `actionlint` predates them. `shellcheck`, run by
  `actionlint` on every shell step, has no finding.
- **The `job` context is read in a step.** A job's own `env` cannot read
  it, so the first step of each new workflow writes the two values to the
  job's environment, and the steps after it read them from there.

## Added after a review of the code, before any run

Nothing above is changed. A review of the code on 2026-12-11 made four
findings.

- **The job's concurrency group could cancel its caller.** A caller that
  kept `telltale.yml`'s group, `telltale-<number>`, at its own level
  would be cancelled by the called job, which had the same group. The
  group is now named for the called workflow alone, and the header says
  a caller needs none.
- **A telltale from the cache is not of the named commit, but of its
  contents.** The setup keys telltale by the manifests and `Sources` the
  commit has (step 4), so a caller that moves its pin to a commit with
  the same contents is given the executable built at the earlier one.
  Its build inputs are the same. S8 is judged on that: the comment names
  the pinned commit, and the run's log shows that the executable was
  built from that commit's manifests and `Sources`, here or for the
  cache. This is said in the workflow's header.
- **A base branch moved back between two checkouts** leaves the base
  commit out of the project's history, and both checks fail, with no
  receipt. `telltale.yml` has the same window. Not changed in this step.
- **`PLAN.md` is changed too**, for its status line and decision 28,
  which "What is to be built" does not list. No file of the tool is.

## How the copy is made, written before it is made

Nothing above is changed. The owner chose, after the code was merged,
that the copy keeps the upstream files and not their history, so the
history the copy has is the one written here. Decision 27 says so too.

- **The pin** is `9db68e9aa8d755f98307512534511182c5e9d1e7`, the merge
  of the code PR. Both calling workflows name it in full. It is not moved
  while the step runs.
- **Each replayed pull request** has a base branch of one commit with no
  parent: the files of the upstream merge commit's first parent, which is
  the base Phase 0 used (each of the five was squashed), and the copy's
  additions below. Its head branch has one commit on it: the files of the
  upstream merge commit, with the same additions. The diff of base to
  head is checked to be the upstream one, file for file, before anything
  is pushed. The upstream base GitHub records for three of the five is
  another commit, the tip of the branch when it was merged; it is not
  used.
- **The default branch** is one commit: the files of the upstream default
  branch at `56a2bc5`, with the same additions.
- **Added on every branch**: `.github/workflows/telltale.yml`, which
  calls `pull-request.yml` for each pull request; `.github/workflows/telltale-caches.yml`,
  started by hand, which calls `caches-call.yml`; and
  `.github/telltale.json`, with no test arguments, as Phase 0 ran this
  package's tests with none but those it chose itself.
- **Left out of every branch**: the file of code owners, which names
  people a pull request in the copy would ask for a review, and the
  configuration of the bot that opens pull requests for updates, which
  would open them in the copy. None of the five changes either.
- **Upstream's two workflows stay in the files**, since one replayed
  pull request changes one of them. They are turned off in the copy's
  settings after the default branch is pushed and before any pull
  request is opened, and the list of the copy's workflows is checked to
  show them off.
- **Written in the copy**: a commit message or a pull request names the
  upstream package in words and a pull request by its number without
  `#`, and gives its title with any `(#number)` taken out. The copy's
  description says it is a copy for this trial. Nothing in it is written
  with `@`, `#` before a number, or a URL, and each message is scanned
  for those before the first push.
- **S3 runs on those commits**: `action/checks.sh` with the workflow's
  arguments, on a clean clone of each head commit, one pull request at a
  time, with telltale built here at the pin and the mutation tool built
  at its pin. The same commits are pushed afterwards; they are not made
  again. Paths of this machine are taken out of what is kept.
- **On GitHub, in this order**: the repository is made and its default
  branch pushed; upstream's workflows are turned off; the caches workflow
  is run by hand, which is also the first run to read `job.workflow_sha`,
  so the step stops there if it is empty; one pull request is opened and
  its comment and log are read for S8; then the other four.

## S9's bounds, set after S3 and before any run on GitHub

Nothing above is changed. S3 ran on 2026-12-11 on this machine, an Apple
M4 Pro with 12 cores, with four jobs. What it gave is in `local/`: each
pull request's two outputs and receipt, and `local/times.jsonl`. Both
checks of one pull request took 89 to 323 seconds; the longest check was
911's mutants, 197 seconds. The runner, `macos-15`, has three cores of an
M1. Step 6 saw it take one to two and a half times as long as this
machine for checks with nothing to build, which says little about a
build. The bounds:

- **Each check** on the runner takes at most four times as long as it
  did here, from the step's start to the line that says it ended, as the
  run's log stamps them.
- **Each job** takes at most 30 minutes, with the caches made before it.
  Its limit is 45.
- **Each comment** has the receipt's lines and three more, the marker, a
  blank line and the last line, and no more than 50 lines in all: one
  screen.

The last of these is known now to fail for one: 908's receipt has 55
lines here, so its comment would have 58. Most of them are the same
reason given again for each of its seven changes, none of which could be
built. It is set at a screen all the same, since that is the question
the step asks; it is not set to what the receipts turned out to be.
