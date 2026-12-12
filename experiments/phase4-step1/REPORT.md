# Phase 4, step 1: one set of checks for the tool as it is

Done on 2026-12-13. What was to be built and what would decide was
written in `ACCEPTANCE.md` before the code. The records this report rests
on are in `runs/`, and the ten faults of Q4 in `faults/`. One review from
outside read the branch after a first form of this report; what it found
is below, and the numbers here are of the runs made after it was put
right.

## Result

**One command now says whether the tool still gives what it gave.**
`python3 regression/run.py run --tool <swift-mutator>` runs 56 cases:
made packages, the receipts made from them, one receipt of a kept pair
of made-up outputs, and three commands. It compares every output byte
for byte with a file under `regression/expected/`. At the last commit
that changed code it gave 56 of 56 as expected twice in this checkout,
with the same bytes for all 120 outputs, and 56 of 56 in a new clone,
in 735.2 s, and left `git status` empty each time.

**Each of ten patches that put a fault into the tool made a case
differ, 10 of 10.** Four of the ten leave the tool's own unit tests
passing. Not all ten catches are of equal weight:

- one patch, of fault 1, does not make the tool do what the list's
  words for that fault say, so of the ten faults as worded 9 of 10 were
  produced and caught, and 1 was not produced;
- fault 9 made a case differ only because that case runs the unit
  tests, and fault 5 only by one count in a case of another shape. A
  case was added for each, and each fault now makes its new case differ
  in its result.

**The step's rule is not met as written**, in two places. One sentence
of Q3 says that with no path of the mutation tool every case of
`telltale mutants` is unknown; two of those 13 cases use a stand-in
kept in the repository, need no path, and ran as expected. That
sentence was wrong, and what it was for holds: no case that needs the
tool is reported as expected without it. And Q4's first fault could not
be made at one place in the tool as it is. Every other expectation
passes.

| | Expectation | Verdict | What was seen |
|---|---|---|---|
| Q1 | What the tool gave, it gives | pass | 47 cases are compared with what an earlier step kept, 46 by an output file and 1 by its exit status alone: 41 of 47 the same bytes, 6 of 47 differ, each of the 6 accounted for by an earlier report, 0 of 47 unaccounted (`runs/q1.json`) |
| Q2 | Twice the same | pass | 56 of 56 cases, 120 of 120 outputs, the same bytes in two runs one after the other, with only the mutation tool's hash set aside (`runs/q2.json`) |
| Q3 | In a new clone | not met to the letter | With the tool's path: 56 of 56 as expected. Without it: 16 of 56 unknown, 40 of 56 as expected, ended with 1; 2 of the 13 cases of `telltale mutants` ran, with the stand-in (`runs/q3.txt`) |
| Q4 | It notices | 10 of 10 patches; 9 of 10 faults as worded, 1 unknown | Each patch made 1 to 7 cases of its part differ. Fault 1's patch is not the fault as the list words it (`runs/q4.json`) |
| Q5 | `run` leaves the checkout as it was | pass | `git status --porcelain` empty before, between and after the two runs here (`runs/q5.txt`) and in the new clone (`runs/q3.txt`) |
| Q6 | At most 15 minutes | pass | 3 of 3 whole runs with the tool under 900 s: 728.0, 699.3 and 735.2 s (`runs/q6.json`, `runs/q3.txt`) |
| Q7 | Nothing private | pass | The scan below of the files of `regression/` and of this folder found nothing |
| Q8 | An agent is told | pass | `AGENTS.md` names `regression/` in its layout, the command, what it needs and its time, and says the runners under `experiments/` are records |

## What the set is

- `regression/run.py`, in Python's standard library, with `run`,
  `record` and `list`. A part (`fail-before`, `mutants`, `receipt`,
  `commands`) or a case can be run alone. It imports no runner under
  `experiments/`; it starts two of them as commands.
- 34 cases of fail-before: the 27 made cases whose outputs step 9 of
  Phase 1 kept, the five packages of step 3 of Phase 3, one on the
  package of step 2 of Phase 1, and one added in this step.
- 13 cases of `telltale mutants`: the package with each outcome, the
  made cases of steps 3 and 4 of Phase 1, two of them with
  `regression/stand_in.py` in the mutation tool's place, and the five
  packages of step 3 of Phase 3.
- 6 receipts: five made from this run's outputs of both checks on one
  commit, and one from a kept pair of made-up outputs,
  `regression/inputs/receipt/mixed-line/`.
- 3 commands: `swift test -j 4`, `experiments/phase3-step8/check.py`
  and `experiments/phase3-step9/accept.py`.
- The packages' commits are the same on any machine: author and
  committer `fixture` with no address, fixed dates, and git run with no
  system or user configuration, with a home folder of its own that is
  empty. So the expected files hold the commit ids, and nothing is set
  aside in the comparison but the hash of the mutation tool's binary,
  in one function, `set_aside`.
- A case that cannot be run is unknown, with its reason, and the run
  then ends with 1. The last lines count the cases as expected, those
  that differ and those unknown, each of how many, and the time.
- A second run in the same checkout does not start while one is going.

## How the step went

The set was added at 95859f0 with 54 cases, and Q1, Q2, Q3, Q5 and Q6
were first recorded of it. Then:

- **The case of the fork workflow runs in full** (1fa6487).
  `ACCEPTANCE.md` named `experiments/phase3-step9/accept.py
  --no-swift-test`, which always ends with 1, since its K8 is then
  unknown. The first runner counted that as expected through a rule of
  its own. The case now runs `accept.py` with no argument, which runs
  `swift test -j 4` itself and ends with 0 when all six of its
  expectations are met.
- **The ten faults of Q4** were written and committed (43a3827) before
  any of them ran, and then run (995b162).
- **Two cases were added** (227318e) after the first round of Q4, for
  faults 5 and 9, and those two faults were run again (a90706d).
- **A review from outside** read the branch at 8451275. Its findings
  were put right in 5f96d2b and dc40406 (below).
- **The final runs** are of dc40406, the last commit that changed code:
  twice in this checkout, and in a new clone with the path and without
  it. `runs/q2.json`, `runs/q3.txt`, `runs/q5.txt` and `runs/q6.json`
  were written again from them, and say which earlier runs they
  replace: two at 95859f0 with 54 cases, 803.8 s and 767.8 s, a clone
  at 95859f0 and a clone at 227318e.

The ten faults were run at 43a3827, and faults 5 and 9 again at
227318e, with the runner as it was then. They were not run again after
the review's changes to the runner.

## Q1: what the tool gave, it gives

`q1.py` reads files only. It compares each expected file's bytes with
the output an earlier step kept, once the commit, the merge base and
the mutation tool's hash are set aside: 27 cases of step 9 of Phase 1,
8 of step 4 of Phase 1, and 10 cases and 2 receipts of step 3 of Phase
3. 46 of the 47 have an output file that an earlier step kept. The
other one, `mutants/p3-broken-manifest`, wrote no output then and
writes none now, and is compared by its exit status, 2 then and 2 now.
41 of 47 are the same. The 6 that differ:

- `fail-before/tests-in-library`, `inherited-in-support` and
  `inherited-across-targets`: the reason says "names XCTest or Testing
  in an import" where it said "in its code". Step 1 of Phase 3 changed
  how test code is told, by an import (`experiments/phase3/REPORT.md`),
  and `experiments/phase3-step3/REPORT.md` found the same difference in
  these three outputs.
- `fail-before/fixture-alone`: 0 of 0 tests where step 9 kept 7 of 7,
  and `fail-before/tests-only`: 0 of 0 where it kept 3 of 3. Since step
  3 of Phase 3 a change with nothing to undo is not built
  (`experiments/phase3-step3/REPORT.md`). `ACCEPTANCE.md` named the
  first and expected the same of every case that undoes nothing.
- `receipt/p3-text-only`, line 7: the reason of a change with nothing
  to undo is one code span where it was two. Step 5 of Phase 3 made it
  one span where its line fits (`experiments/phase3-step5/REPORT.md`).

No difference is left that no report accounts for.

The 47 are of 56 cases. The 9 that no earlier step's output stands
behind: the 3 commands; 4 receipts (`p3-comment-only`, `p3-source`,
`fixture`, `mixed-line`); `fail-before/fixture`; and
`fail-before/ends-early-with-the-change`. Their expected files are what
the tool gives now. The two added in this step were read line by line
against the tool's rules before they were kept (below), and the review
read them too and found them right by those rules.

## Q2: twice the same

Two runs of the whole set, one after the other, in this checkout with
the code of dc40406, gave the same sha256 for each of the 120 outputs
of the 56 cases, as written and as set aside. Each case's exit status
is counted as one of its outputs. Nothing was set aside but the
mutation tool's hash.

## Q3: in a new clone

A clone at dc40406, in a folder with nothing else, built there
(`runs/q3.txt`). With the tool's path: 56 of 56 as expected, in 735.2
s, ended with 0. With no path, the whole set again: 40 of 56 as
expected and 16 of 56 unknown, in 534.8 s, ended with 1. The 16 are the
11 cases of `telltale mutants` that use the tool and the 5 receipts
made from their outputs; each says why, and none is reported as
expected. The 40 that ran: the 34 cases of fail-before,
`mutants/unblamable` and `mutants/other-baseline`, which use the
stand-in, `receipt/mixed-line`, which is made from kept files, and the
3 commands.

The clone's `git status --porcelain` was empty after the build, between
the two runs and after both.

## Q4: it notices

Each fault was put in with `git apply`, in a worktree at 43a3827, built
with `swift build -j 4`, and the part of the set for its check was run
there. Then `swift test -j 4` was run alone, for information. The
worktree was put back with `git checkout -- .`, and its `git status
--porcelain` was empty before the next fault. The build of telltale had
another sha256 with each fault, so each run was of a build with its
fault in. `faults/README.md` gives each fault, the place it changes and
what once put it right.

| Fault | File and function changed | Cases run | Cases that differ | `swift test` alone |
|---|---|---|---|---|
| 1. The console's lines of skips not read | `TestReport.swift`, `TestReport.read` | 33 | 3: `printed-skip`, `skips-itself`, `skips-without-printed` | fails |
| 2. A touched test target's tests not asked to pass | `FailBefore.swift`, `FailBeforeRun.compare` | 33 | 7: `skips-itself`, `split-declaration`, `st-left-out`, `odd-declarations`, `st-switched-off`, `tests-not-run`, `one-left-out` | fails |
| 3. A file of no target undone | `FailBefore.swift`, `plan()` in `FailBeforeRun.run` | 33 | 4: `fixture-outside`, `fixture-alone`, `root-tests`, `p3-text-only` | passes |
| 4. A target with test code judged | `FailBefore.swift`, `plan()` in `FailBeforeRun.run` | 33 | 2: `inherited-in-support`, `inherited-across-targets` | passes |
| 5. A process that ended early taken for passed | `TestReport.swift`, `TestReport.passed` | 33 | 1: `nested-class`, by one count | fails |
| 6. No line coverage | `MutantsRun.swift`, `MutantsRun.run` | 13 | 2: `mutants/early`, `mutants/resumed` | passes |
| 7. A timeout called killed | `Verdict.swift`, `Judge.judge` | 13 | 1: `mutants/fixture` | fails |
| 8. Backticks counted by character | `Receipt.swift`, `Receipt.code` | 17 | 1: `commands/phase3-step9-accept` | fails |
| 9. A mixed line sorted as not determinable | `Receipt.swift`, `Receipt.init(mutants:failBefore:)` | 17 | 1: `commands/phase3-step9-accept`, through the unit tests only | fails |
| 10. The fork's files not held to the head commit | `action/fork-outputs.py`, `member` | 1 | 1: `commands/phase3-step9-accept` | passes |

No case was unknown in any of the ten runs. **10 of 10 patches made a
case of the part that was run differ**, with the set as it was when the
patches were committed. `swift test -j 4` alone fails for 6 of 10 and
passes for 4 of 10 (faults 3, 4, 6 and 10).

What each rests on, from `runs/q4.json`:

- **Fault 1.** `printed-skip` gives `testsNotice` where
  `notDeterminable` is expected: a test of which a printed line says it
  was skipped is a witness. `skips-itself` gives another reason, and
  `skips-without-printed` counts 7 passed where 6 are expected. **The
  patch is not the fault as the list words it.** The list says that
  fail-before "takes an XCTest test that skipped itself for one that
  passed: the console's lines of skips are not read". The patch makes
  the second half true. The first does not follow from it in the tool
  as it is: since step 7 of Phase 1 a test also needs XCTest's line
  that it passed, which a test that truly skipped itself does not have,
  and `skips-without`, the case of that shape, is as expected with the
  patch in. No one place in the tool makes the list's first half true.
  The list was fixed before this was known, and is left as it was.
- **Fault 2.** Each of the 7 gives `noTestNotices` where a test of the
  touched target did not pass and `notDeterminable` is expected.
- **Fault 3.** Each of the 4 puts back a file that it is expected to
  keep as no target's; `fixture-alone` and `p3-text-only` are then
  judged where they have nothing to undo.
- **Fault 4.** Both give `testsNotice`, with a test inherited from the
  undone file's target as a witness, where `notDeterminable` is
  expected.
- **Fault 5.** `nested-class` counts 7 tests passed with the change
  where 6 are expected: a test XCTest never ran counts as passed. Its
  result is still `notDeterminable`, from another check. No case then
  had a test whose process ends early with the change, which is the
  list's words.
- **Fault 6.** In `early` 6 changes, and in `resumed` 2, are "survived"
  where "not reached" is expected.
- **Fault 7.** In `fixture` the change that timed out is "killed": 8
  killed and 4 not determinable where 7 and 5 are expected.
- **Fault 8.** `accept.py` failed K5, 0 of 6 cases, with text of the
  fork's files outside a code span in each receipt and comment, and K8.
  The five receipts of the set were as expected: none of them holds a
  backtick with a combining mark after it.
- **Fault 9.** `accept.py` failed K8 only: the unit tests failed inside
  it, and K2 to K6 passed. The five receipts of the set, and
  `commands/phase3-step8-check`, were as expected. No receipt of the
  set then had a line with both a change no test noticed and one not
  determinable.
- **Fault 10.** `accept.py` failed K4, 11 of 12 cases: a member of
  another commit was taken for the pull request's. K8 passed.

So, of the ten faults as the list words them: 9 of 10 were produced by
their patch and made a case differ, and 1 of 10, fault 1, was not
produced, which is unknown and not a catch. Of the 9, three rest on the
one command case alone (8, 9 and 10), one of those on the unit tests
inside it (9), and one on a single count (5).

### Two cases added after the first round

Q4's rule counts a fault as caught if a case of its part differs, and
says of `swift test` alone that no rule reads it. Fault 9 made a case
differ only through the unit tests that a command case runs, and fault
5 only by a count in a case of another shape. Neither is a miss by the
rule. A case was added for each all the same, and the number before is
left as it was.

- **`receipt/mixed-line`** is a receipt of a pair of outputs written by
  hand, with counts that add up: 19 changed lines, 4 of them with small
  changes, 9 changes in all. One line has a change no test noticed, one
  caught and one that timed out; one has a change no test ran and one
  not determinable; one has a change caught and one not determinable;
  one has two caught. The tool lists the first two as unnoticed, the
  third as not determinable and the fourth as proven, which is the rule
  of Phase 2, a line is as its worst change, and what the unit test
  `aChangeThatIsNotDeterminableOnALineWithASurvivorIsStillListed` asks.
- **`fail-before/ends-early-with-the-change`** is a made package. With
  the change, the code under test ends the process of one XCTest test
  with status 0 before its assertion, so XCTest never says that it
  passed, and SwiftPM's report has it as passed. Without the change the
  assertion fails. The tool gives `notDeterminable`, with 6 of 7 tests
  passed and no witness: by step 7 of Phase 1 a test whose process ends
  early with the change did not pass with it, and so is no witness.

Run again at 227318e, each in a worktree of its own:

| Fault | Cases run | Cases that differ |
|---|---|---|
| 5 | 34 | 2: `nested-class`, by one count as before; `ends-early-with-the-change`, which gives `testsNotice` with that test as a witness |
| 9 | 18 | 2: `receipt/mixed-line`, in all three of its files, with 0 lines unnoticed where 2 are expected; `commands/phase3-step9-accept`, through K8 as before |

### One run outside the ten: faults 1 and 5 together

Added after the review, and not counted above. The patches of faults 1
and 5 together are what it takes for a test that skipped itself to
count as passed: skips are not read, and a test needs no line from
XCTest that it passed. At dc40406, in a worktree of its own, 5 of 34
cases of fail-before differ. In `skips-itself` the test that always
skips itself is counted among those that passed, 7 where 6 are
expected. `skips-without`, in which a test passes with the change and
skips itself without it, is as expected byte for byte: a third check of
step 7 of Phase 1, which compares what the console says of each XCTest
test in the two runs, still gives `notDeterminable`. So the two
together show in a count and in no result: `printed-skip` and
`ends-early-with-the-change` change their result as each did with one
patch alone, and `skips-without-printed` and `nested-class` differ by
the same count. `swift test -j 4` alone fails with both in, in 1 test.

## Q5: `run` leaves the checkout as it was

`git status --porcelain` was empty before the first of the two runs
here, between them and after the second. In the new clone it was empty
after the build and after each run.

## Q6: time

The whole set with the tool, four jobs, one build at a time, on the
owner's machine, at the code of dc40406:

| Run | Cases | Total | fail-before | mutants | receipt | commands |
|---|---|---|---|---|---|---|
| Here, first | 56 | 728.0 s | 498.5 s | 211.4 s | 0.0 s | 17.8 s |
| Here, second | 56 | 699.3 s | 479.7 s | 201.7 s | 0.0 s | 17.5 s |
| New clone | 56 | 735.2 s | 496.0 s | 216.5 s | 0.0 s | 22.8 s |

The parts are the sums of the cases' times, which the records give to a
tenth of a second. The slowest case in each run is `mutants/fixture`:
52.6 s, 50.8 s and 53.7 s. After it come four other cases of `telltale
mutants`, `early`, `no-coverage`, `resumed` and `capture`, at 19.9 to
24.2 s each. Most cases of fail-before take 16 to 20 s: two builds of a
small package and two runs of its tests. Each case's time is in the
records. The longest of the three, 735.2 s, is 164.8 s under the limit.
The two runs these replace, of 54 cases at 95859f0, took 803.8 s and
767.8 s (`runs/q6.json` names them).

## Q7: nothing private

A search of every file git tracks under `regression/` and
`experiments/phase4-step1/`, this report among them, for a path under
the folders of users' homes, of mounted volumes and of temporary files,
for anything of the form of an e-mail address, for the name of the
account's home folder, and for this machine's host and computer names,
found no line. The records name the mutation tool's binary as `<the
SwiftMutator binary>`. The made packages' commits have no address.

## Q8: an agent is told

`AGENTS.md` has a bullet for `regression/` in its layout. Its section
on building and running gives `python3 regression/run.py run --tool
<swift-mutator>` as what to run after a change to the tool, with what
it needs, `cmark-gfm` and macOS's `sandbox-exec` among it, and that its
56 cases took 12 minutes in a new clone here. The one sentence that
named step 9's runner of Phase 1 as the one to run after a change to
fail-before now says that it, like the other runners under
`experiments/`, is a record of what the tool was at its step. The Rules
section is not changed.

## What a review found

One review from outside read the commits up to 8451275. It ran parts of
the set, read the two late cases against the tool's rules and found
them right, and saw that the ten patches apply. It made nine findings.
Each was first shown again here with a probe, then put right, and the
probe run again; `runs/review.txt` has each probe before and after.

1. **A case with only an exit status could pass for the wrong reason.**
   `mutants/p3-broken-manifest` expects status 2 and no output, and any
   error of the command line that ends with 2 gave that: with a number
   of jobs of 0 it was "as expected" though the tool never read the
   manifest. Such a case now names a piece of text that its log must
   hold, in `run` and in `record`, and is unknown without one. It is
   the one such case of the 56.
2. **Two runs at once in one checkout** could read each other's
   outputs. A run now holds a lock, and a second one says why it does
   not start and ends with 1.
3. **A user's own file of git ignores** could change a made package,
   and the runner then ended through an exception with no last lines.
   Git now gets an empty home folder of its own and no ignore or
   attributes file, and the 77 commits of the 38 made packages have the
   ids they had. If a package cannot be made, its cases are unknown and
   the run goes on.
4. **`record` took a crash for what is expected.** A command ended by a
   signal or by the time limit is now unknown in `run` and in `record`,
   and nothing is recorded of it.
5. **The command cases** ran this checkout's build whatever
   `--telltale` named, and a child that said only that one of its own
   expectations was unknown came out as "differs". With another build
   named they are now unknown and not run; and `accept.py` ending with
   1 with nothing not met and something unknown is unknown, with its
   line as the reason. Nothing but status 0 is "as expected".
6. **`q1.py` compared lines**, so a receipt that lost its last line
   break read "same", and an output there now and not then ended it
   with an exception. It compares bytes first now. Its answer for each
   of the 47 is as before. The first form of this report said "47
   outputs"; it is 46 outputs and one case with none.
7. **Q2 was marked pass for a set that had not been run twice.** The
   first form of this report had two runs of 54 cases at 95859f0 and
   said so, and passed it. The set as it is was then run twice: above.
8. **Q4 said more than its runs showed.** The record listed no fault as
   not written as described, while fault 1 is not; and the first form
   of this report gave "10 of 10 caught" as its headline. The record
   and this report now give both counts, and what each catch rests on.
9. **Three smaller things**: the hash is set aside wherever it stands
   in an output, which the runner's own words now say; the record of
   the last run was written through a link if one stood in its place;
   and a command stopped at the time limit could leave a child running.
   The last two are put right.

The runner as changed after the review has had no second review.

## Where the expectations were wrong or not met to the letter

- **Q3: "each case of `telltale mutants` … is unknown" with no path.**
  Two of its 13 cases run with `regression/stand_in.py`, which is in
  the repository, and need no path. They ran as expected.
- **Q4, fault 1** cannot be made at one place, as above.
- **The command `accept.py --no-swift-test`** cannot end with 0. That
  form was wrong in `ACCEPTANCE.md`; the case runs `accept.py` in full.
  The tool's unit tests then run twice in the whole set, once in
  `commands/swift-test` and once inside that case.
- **The receipts.** `ACCEPTANCE.md` says that if no case gives a pair
  with a change no test noticed, one not reached and one not
  determinable, one is made. None did, so `fail-before/fixture` was
  added, a run of fail-before on the package of step 2 of Phase 1, and
  `receipt/fixture` is made from it and `mutants/fixture`. The receipt
  that names a file kept as no target's is `receipt/p3-text-only`.
- **Q4: "with the list of cases that differed."** That list is in
  `runs/q4.json` and not beside each patch; `faults/README.md` points
  to it.
- **Q4's rule let weak catches count.** It did not say that a case
  which runs the unit tests is to be set apart, though it set `swift
  test` alone apart.
- **One more thing is looked at beside the bytes**: the log of the one
  case that has only its exit status, for the piece of text its
  definition names, and the lines of `accept.py`, to tell unknown from
  not met. `ACCEPTANCE.md` spoke of bytes and of what is set aside, and
  not of a log.

## Known and not covered

From `ACCEPTANCE.md`:

- **No real package.** The four pull requests of
  `apple/swift-collections` are not in the set, since they need a clone
  of it. Step 9's runner of Phase 1 still runs them.
- **Not run on GitHub.** Whether a workflow runs the set on each pull
  request of this repository is the owner's to decide, now that the
  time is known.
- **What is expected was recorded from the tool.** Q1 ties 47 cases to
  what earlier steps kept and checked, and Q4 shows that the set
  differs for nine faults of kinds that earlier steps found. Neither
  shows that an output is right where no earlier step looked.
- **One toolchain.** The expected files are of Swift 6.4.2. With
  another release a difference may be the compiler's and not the
  tool's. The runner says so in a line when the release is another.

Found in this step:

- **Faults 8 and 10 make one case only differ**, `accept.py`, which is
  one command with many checks: its line in the set says only that it
  ended with 1, and its own log says which check failed. No receipt of
  the set holds a backtick with a combining mark after it.
- **Ten faults are ten.** The set was not tried against any other.
- **The comparison is of bytes**, so a change to the tool that is meant
  to change an output makes its cases differ until `record` is run and
  the difference read in `git diff`. Nothing but that reading tells a
  meant difference from a fault.
- **`mutants/p3-broken-manifest` now holds the tool to what it does
  with a manifest that does not compile**: it ends with 2 and writes
  no output. Step 3 of Phase 3 left open whether it should write a
  receipt's worth of output there. A step that changes that will make
  this case differ, as meant.

## What decides

By the rule in `ACCEPTANCE.md`:

- Q1 has no difference that no report accounts for, so its line does
  not apply.
- Q2 passes, and Q6 passes.
- Q3, read as written, is not met, and the rule's line for it says that
  the set cannot be relied on yet. What is not met is the expectation's
  own sentence, which was wrong, and not something the set did: no case
  was reported as expected that did not run.
- Q4: no fault that was produced was missed. One of the ten was not
  produced as worded, which is unknown, and unknown counts as not
  passed. The rule's line for Q4 speaks of a fault that is missed and
  of a case added for it; it has no line for a fault that cannot be
  made. The run of faults 1 and 5 together is what there is in its
  place, and it is outside the ten.
- So "all pass" is not met as written, on Q3's sentence and on Q4's
  first fault. With Q3's sentence read as what it was for and fault 1
  set aside as one that cannot be made, the rule says that the set is
  what a later step is checked with, starting with the next,
  fail-before by itself. Which reading stands is the owner's to say.

## Reproducing

```sh
swift build -j 4
python3 regression/run.py run --tool <swift-mutator>   # about 12 minutes here
python3 experiments/phase4-step1/q1.py                 # writes runs/q1.json from files
```

For a fault of Q4, in a worktree of the commit that added `faults/`:
`git apply experiments/phase4-step1/faults/<patch>`, `swift build -j
4`, then the command `runs/q4.json` gives for that fault.
