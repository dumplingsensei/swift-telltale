# Phase 4, step 1: one set of checks for the tool as it is

Written on 2026-12-12, before the code. If an expectation below turns out
to be wrong, the report says so. It is not changed here after the fact.

## Why

Each step so far has a runner that records what the tool was at that
step. Most no longer pass with the tool as it is, since later steps
changed the schema, the reasons and the wording they look for. The one
named to run after a change to fail-before, step 9's of Phase 1, has one
check that fails by design since step 3 of Phase 3, one that is unknown
in a new clone, and a `check` that writes committed files again. The
runner of step 2 of Phase 2 stops before its first check. So after a
change to the tool there is no one command whose answer can be read as
"what it did before, it still does".

The owner chose this as the next step (decision 33), before fail-before
is made a check that runs by itself: that step changes the tool, and
this one is what says the change broke nothing.

## What is built

A folder `regression/` at the root, with one runner, `regression/run.py`,
in Python's standard library only.

- **It runs in a new clone of this repository.** It needs a Swift
  toolchain, a build of telltale and, for the cases of `telltale
  mutants`, the mutation tool's binary, whose path it is given. It needs
  no clone of another package, no commit of the earlier history, no
  network and nothing under `.work/` that it does not make itself.
- **It imports no runner under `experiments/`.** Those stay as they are,
  as records. It may start one as a command where this file says so.
- **Its cases are packages it makes itself**, with the dates, the names
  and the git settings of their commits fixed, so that a case is the
  same commits on any machine.
- **What is expected is in files**, under `regression/expected/`, one for
  each output of each case, and the runner compares bytes. One field is
  set aside, the hash of the mutation tool's binary, which is of the
  machine's own build. If anything else has to be set aside to make two
  runs agree, the runner names it where it does so, and the report says
  why.
- **`run` writes no committed file.** After it, `git status` is as
  before. A second command, `record`, writes `regression/expected/`
  again; what it changes is then read in `git diff` before it is
  committed.
- **A part can be run alone**: the cases of one check, or one case.
- **Its last lines give counts with their denominators**: cases that are
  as expected, cases that differ, cases that are unknown, of how many;
  and the time each case took. It ends with 0 only if every case is as
  expected. A case that could not be run is unknown, with its reason,
  and the run then ends with 1.
- It also names the toolchain the expected files were recorded with, and
  says so in a line if the one it runs with is another.

### The cases

**Fail-before, made packages.** The 27 made cases whose outputs step 9
of Phase 1 kept, under `experiments/phase1-step9/outputs/`: every file
there but `825.json`, `827.json`, `885.json` and `888.json`, which are of
`apple/swift-collections` and need its clone. Each is there because a
step or a review found a wrong answer of that shape.

**Both checks, nothing to look at.** The five made packages of step 3 of
Phase 3, whose outputs are under `experiments/phase3-step3/outputs/`.

**Mutants, made packages.** The package of step 2 of Phase 1 that has
each outcome (17 small changes: 7 caught, 3 not noticed, 2 not reached,
5 not determinable, as step 3 of Phase 1 found), and the cases of step 4
of Phase 1 that are made packages and not pull requests, as kept under
`experiments/phase1-step4/outputs/`.

**Receipts.** For every case above in which both checks ran on one
commit, the three files `telltale receipt` writes. Among them is to be
at least one with a change no test noticed, one not reached and one not
determinable, and one that names a file kept as no target's. If no case
above gives such a pair, one is made for it, and the report says so.

**As commands, each one case:** `swift test`;
`experiments/phase3-step8/check.py`; and
`experiments/phase3-step9/accept.py --no-swift-test`.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed.

**Q1. What the tool gave, it gives.** For each case with a kept output
of an earlier step, the tool's output now is that kept output, byte for
byte once the two commit ids and the binary's hash are set aside. n of
n. Known before the run: `fixture-alone` now counts 0 of 0 tests where
step 9 kept 7 of 7, since step 3 of Phase 3 no longer builds a change
with nothing to undo. The same is expected of every case that undoes
nothing. Every other difference is listed in the report with the step
whose report says why. A difference no report accounts for is a
finding: it is not written into `regression/expected/` as if it were
expected, and the report puts it to the owner.

**Q2. Twice the same.** Two runs of the whole set, one after the other,
give the same bytes for every output of every case, with nothing set
aside but what the runner names. n of n.

**Q3. In a new clone.** In a new clone of this repository at the step's
commit, in a folder with nothing else, with telltale built there and
the mutation tool's path given: every case is as expected. With no path
given, each case of `telltale mutants` and each receipt that needs one
is unknown, no case is reported as expected that did not run, and the
run ends with 1.

**Q4. It notices.** Ten faults are put into the tool, one at a time, in
a worktree of its own: each is a build with one fault, and the part of
the set for the check the fault is in is run. A fault is caught if at
least one case differs. n of 10. For each, the report also says whether
`swift test` alone fails, which no rule here reads. The faults, each of
which an earlier step or review once put right:

1. fail-before takes an XCTest test that skipped itself for one that
   passed: the console's lines of skips are not read.
2. fail-before does not ask that every test of a touched test target
   passed with the change.
3. fail-before undoes a changed file that is no target's.
4. fail-before judges a change that undoes a file of a target with test
   code in it.
5. fail-before takes an XCTest test whose process ended early with the
   change for one that passed with it.
6. `telltale mutants` does not use line coverage: a change on a line no
   test ran is "survived".
7. `telltale mutants` calls a change whose run timed out "killed".
8. The receipt counts a backtick by Swift character and not by Unicode
   scalar when it makes a code span.
9. The receipt sorts a line with a change no test noticed and a change
   not determinable as not determinable.
10. `action/fork-outputs.py` does not ask that the fork's files are of
    the run's head commit.

Each fault is kept as a patch under `experiments/phase4-step1/faults/`,
with the list of cases that differed. The patches are written, and this
list is fixed, before the first of them is run.

**Q5. `run` leaves the checkout as it was.** After a run of the whole
set, `git status --porcelain` is empty in a checkout where it was empty
before.

**Q6. Time.** The whole set takes at most 15 minutes on the owner's
machine with four jobs, one build at a time. The time of each case is
in the report.

**Q7. Nothing private** in `regression/` and in what the step keeps: no
path or name of this machine, no e-mail address.

**Q8. An agent is told.** `AGENTS.md` names `regression/run.py` as what
to run after a change to the tool, with its command and its time, and
says of the earlier runners that they are records.

## What decides

All pass: the set is what a later step is checked with, starting with
the next, fail-before by itself.

Q1 has a difference no report accounts for: that comes first, before
the set is used for anything, since it may be a fault in the tool as it
is today.

Q4 misses a fault: the report names it. A case may be added that
catches it, and the report says which cases were added after a fault
was seen to be missed; n of 10 is given both before and after.

Q6 fails: the report says where the time goes and what a shorter set
would leave out. Nothing is left out without the owner's word.

Q2 or Q3 fails: the set cannot be relied on yet, and that is put right
before anything else.

## Known beforehand, and not covered

- **No real package.** The four pull requests of
  `apple/swift-collections` are not in the set, since they need a clone
  of it. The earlier runner still runs them.
- **Not run on GitHub.** Whether a workflow runs the set on each pull
  request of this repository is the owner's to decide after the time is
  known.
- **What is expected was recorded from the tool.** Q1 ties it to what
  earlier steps kept and checked, and Q4 shows that the set can fail.
  Neither shows that an output is right where no earlier step looked.
- **One toolchain.** The expected files are of Swift 6.4.2. With another
  release a difference may be the compiler's and not the tool's.
