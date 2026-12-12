# Phase 4, step 1: one set of checks for the tool as it is

Done on 2026-12-13. What was to be built and what would decide was
written in `ACCEPTANCE.md` before the code. The records this report rests
on are in `runs/`, and the ten faults of Q4 in `faults/`.

## Result

**One command now says whether the tool still gives what it gave.**
`python3 regression/run.py run --tool <swift-mutator>` runs 56 cases:
made packages, the receipts made from them, one receipt of a kept pair
of made-up outputs, and three commands. It compares every output byte
for byte with a file under `regression/expected/`. In a new clone at the
last commit that changed code it gave 56 of 56 as expected, in 720.4 s,
and left `git status` empty (`runs/final.txt`).

**It noticed each of ten faults put into the tool, 10 of 10 by the rule
as written**, one at a time. Four of the ten leave the tool's own unit
tests passing. Two of the ten catches were weak: fault 9 made a case
differ only because that case runs the unit tests, and fault 5 only by
one count in a case of another shape. A case was added for each, and
each fault now makes its new case differ in its result.

**The step's rule is not met as written.** One sentence of Q3 says that
with no path of the mutation tool every case of `telltale mutants` is
unknown. Two of those 13 cases use a stand-in kept in the repository,
need no path, and ran as expected. The sentence was wrong; what it was
for holds: no case that needs the tool is reported as expected without
it. Every other expectation passes.

| | Expectation | Verdict | What was seen |
|---|---|---|---|
| Q1 | What the tool gave, it gives | pass | 47 outputs have a kept output of an earlier step: 41 of 47 the same bytes, 6 of 47 differ, each of the 6 accounted for by an earlier report, 0 of 47 unaccounted (`runs/q1.json`) |
| Q2 | Twice the same | pass | 54 of 54 cases, 114 of 114 outputs, the same bytes in two runs one after the other, with only the mutation tool's hash set aside (`runs/q2.json`); the 2 cases added later, twice each, the same bytes |
| Q3 | In a new clone | not met to the letter | With the tool's path: 56 of 56 as expected. Without it, of the 24 cases of the two parts that can need it: 16 of 24 unknown, 8 of 24 as expected, ended with 1; 2 of the 13 cases of `telltale mutants` ran, with the stand-in (`runs/final.txt`, `runs/q3.txt`) |
| Q4 | It notices | 10 of 10 | Each fault made 1 to 7 cases of its part differ. 10 of 10 before any case was added and 10 of 10 after; 2 cases were added for 2 weak catches (`runs/q4.json`) |
| Q5 | `run` leaves the checkout as it was | pass | `git status --porcelain` empty before and after the two runs here (`runs/q5.txt`) and in the two new clones (`runs/q3.txt`, `runs/final.txt`) |
| Q6 | At most 15 minutes | pass | 4 of 4 whole runs with the tool under 900 s: 803.8, 767.8, 764.5 and 720.4 s (`runs/q6.json`, `runs/q3.txt`, `runs/final.txt`) |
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
  system or user configuration. So the expected files hold the commit
  ids, and nothing is set aside in the comparison but the hash of the
  mutation tool's binary, in one function, `set_aside`.
- A case that cannot be run is unknown, with its reason, and the run
  then ends with 1. The last lines count the cases as expected, those
  that differ and those unknown, each of how many, and the time.

## What changed after the first records

The set was added at commit 95859f0, with 54 cases, and Q1, Q2, Q3, Q5
and Q6 were recorded of it. Then:

- **The case of the fork workflow runs in full** (1fa6487).
  `ACCEPTANCE.md` named `experiments/phase3-step9/accept.py
  --no-swift-test`, which always ends with 1, since its K8 is then
  unknown. The first runner counted that as expected through a rule of
  its own that read the command's lines. That rule is gone: the case
  runs `accept.py` with no argument, which runs `swift test -j 4`
  itself and ends with 0 when all six of its expectations are met, and
  every command case is judged by one rule, that it ends with 0.
- **The ten faults of Q4** were written and committed (43a3827) before
  any of them ran, and then run (995b162).
- **Two cases were added** (227318e) after the first round of Q4, for
  faults 5 and 9, and those two faults were run again (a90706d).
- **The final run** (`runs/final.txt`) is of 227318e in a new clone,
  with the path and then without it.

Q2's two runs are of 95859f0, with 54 cases and the earlier form of the
command case. The whole set was not run twice again after the changes.
The case that changed has one output, its exit status, which was 0 in
the final run, and each of the two added cases was run twice and gave
the same bytes.

## Q1: what the tool gave, it gives

`q1.py` reads files only. It compares each expected file with the
output an earlier step kept, once the commit, the merge base and the
mutation tool's hash are set aside: 27 outputs of step 9 of Phase 1, 8
of step 4 of Phase 1, and 10 outputs and 2 receipts of step 3 of Phase
3. 41 of 47 are the same bytes. The 6 that differ:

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
against the tool's rules before they were kept (below).

## Q2: twice the same

Two runs of the whole set, one after the other, in this checkout at
95859f0, gave the same sha256 for each of the 114 outputs of the 54
cases, as written and as set aside. Each case's exit status is counted
as one of its outputs. Nothing was set aside but the mutation tool's
hash.

## Q3: in a new clone

A clone at 95859f0, in a folder with nothing else, built there
(`runs/q3.txt`). With the tool's path: 54 of 54 as expected, in 764.5 s,
ended with 0. With no path: 38 of 54 as expected and 16 of 54 unknown,
in 521.9 s, ended with 1.

A second clone, at 227318e (`runs/final.txt`). With the path: 56 of 56
as expected, in 720.4 s, ended with 0. Then the parts `mutants` and
`receipt` with no path, 24 cases with the cases of fail-before that the
receipts are made from: 16 of 24 unknown and 8 of 24 as expected, in
70.1 s, ended with 1. The 16 are the 11 cases of `telltale mutants`
that use the tool and the 5 receipts made from their outputs; each says
why, and none is reported as expected. The 8 that ran: the 5 cases of
fail-before, `mutants/unblamable` and `mutants/other-baseline`, which
use the stand-in, and `receipt/mixed-line`, which is made from kept
files.

Each clone's `git status --porcelain` was empty before and after.

## Q4: it notices

Each fault was put in with `git apply`, in a worktree at 43a3827, built
with `swift build -j 4`, and the part of the set for its check was run
there. Then `swift test -j 4` was run alone, for information. The
worktree was put back with `git checkout -- .`, and its `git status
--porcelain` was empty before the next fault. The build of telltale had
another sha256 with each fault, so each run was of a build with its
fault in. `faults/README.md` gives each fault, the place it changes and
what once put it right.

| Fault | File and function changed | Cases run | Cases that differ | Caught | `swift test` alone |
|---|---|---|---|---|---|
| 1. A skipped XCTest test taken for passed | `TestReport.swift`, `TestReport.read` | 33 | 3: `printed-skip`, `skips-itself`, `skips-without-printed` | yes | fails |
| 2. A touched test target's tests not asked to pass | `FailBefore.swift`, `FailBeforeRun.compare` | 33 | 7: `skips-itself`, `split-declaration`, `st-left-out`, `odd-declarations`, `st-switched-off`, `tests-not-run`, `one-left-out` | yes | fails |
| 3. A file of no target undone | `FailBefore.swift`, `plan()` in `FailBeforeRun.run` | 33 | 4: `fixture-outside`, `fixture-alone`, `root-tests`, `p3-text-only` | yes | passes |
| 4. A target with test code judged | `FailBefore.swift`, `plan()` in `FailBeforeRun.run` | 33 | 2: `inherited-in-support`, `inherited-across-targets` | yes | passes |
| 5. A process that ended early taken for passed | `TestReport.swift`, `TestReport.passed` | 33 | 1: `nested-class`, by one count | yes | fails |
| 6. No line coverage | `MutantsRun.swift`, `MutantsRun.run` | 13 | 2: `mutants/early`, `mutants/resumed` | yes | passes |
| 7. A timeout called killed | `Verdict.swift`, `Judge.judge` | 13 | 1: `mutants/fixture` | yes | fails |
| 8. Backticks counted by character | `Receipt.swift`, `Receipt.code` | 17 | 1: `commands/phase3-step9-accept` | yes | fails |
| 9. A mixed line sorted as not determinable | `Receipt.swift`, `Receipt.init(mutants:failBefore:)` | 17 | 1: `commands/phase3-step9-accept` | yes, through the unit tests only | fails |
| 10. The fork's files not held to the head commit | `action/fork-outputs.py`, `member` | 1 | 1: `commands/phase3-step9-accept` | yes | passes |

No case was unknown in any of the ten runs. **10 of 10 were caught**
with the set as it was when the patches were committed. `swift test -j
4` alone fails for 6 of 10 and passes for 4 of 10 (faults 3, 4, 6 and
10).

What each catch rests on, from `runs/q4.json`:

- **Fault 1.** `printed-skip` gives `testsNotice` where
  `notDeterminable` is expected: a test of which a printed line says it
  was skipped is a witness. `skips-itself` gives another reason, and
  `skips-without-printed` counts 7 passed where 6 are expected. The
  case named for this shape, `skips-without`, is as expected: since
  step 7 of Phase 1 a test also needs XCTest's line that it passed,
  which a test that truly skipped itself does not have. So the fault as
  the list words it, a skipped test taken for one that passed, does not
  come of its one place alone. The patch is the list's second half,
  that the console's lines of skips are not read.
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
  The five receipts of the set were as expected.
- **Fault 9.** `accept.py` failed K8 only: the unit tests failed inside
  it, and K2 to K6 passed. The five receipts of the set, and
  `commands/phase3-step8-check`, were as expected. No receipt of the
  set then had a line with both a change no test noticed and one not
  determinable.
- **Fault 10.** `accept.py` failed K4, 11 of 12 cases: a member of
  another commit was taken for the pull request's. K8 passed.

### Two cases added after the first round

Q4's rule counts a fault as caught if a case of its part differs, and
says of `swift test` alone that no rule reads it. Fault 9 was caught by
that rule only through the unit tests that a command case runs, and
fault 5 only by a count in a case of another shape. Neither is a miss
by the rule. A case was added for each all the same, and the number
before is left as it was.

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

## Q5: `run` leaves the checkout as it was

`git status --porcelain` was empty before the first run of Q2, between
the two and after the second. In each new clone it was empty after the
build and after the runs.

## Q6: time

The whole set with the tool, four jobs, one build at a time, on the
owner's machine:

| Run | Cases | Total | fail-before | mutants | receipt | commands |
|---|---|---|---|---|---|---|
| Q2, first (95859f0) | 54 | 803.8 s | 578.9 s | 207.9 s | 0.0 s | 16.9 s |
| Q2, second (95859f0) | 54 | 767.8 s | 530.3 s | 223.0 s | 0.0 s | 14.4 s |
| Q3, new clone (95859f0) | 54 | 764.5 s | not summed | | | |
| Final, new clone (227318e) | 56 | 720.4 s | 489.3 s | 209.1 s | 0.0 s | 21.9 s |

The parts are the sums of the cases' times, which the records give to a
tenth of a second. The part `commands` takes longer in the final run,
since its case of `accept.py` now runs the unit tests too.

The slowest case in each run is `mutants/fixture`: 51.7 s, 70.8 s and
52.3 s in the two runs of Q2 and the final run. After it, in the final
run: `mutants/early` 23.5 s, `mutants/no-coverage` 22.6 s,
`mutants/resumed` 21.7 s and `mutants/capture` 20.8 s. Most cases of
fail-before take 16 to 20 s: two builds of a small package and two runs
of its tests. Each case's time is in the records. The longest run,
803.8 s, is 96.2 s under the limit, with 54 cases; the one run of 56
cases took 720.4 s.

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
it needs and that its 56 cases took 12 minutes in a new clone here. The
one sentence that named step 9's runner of Phase 1 as the one to run
after a change to fail-before now says that it, like the other runners
under `experiments/`, is a record of what the tool was at its step. The
Rules section is not changed.

## Where the expectations were wrong or not met to the letter

- **Q3: "each case of `telltale mutants` … is unknown" with no path.**
  Two of its 13 cases run with `regression/stand_in.py`, which is in
  the repository, and need no path. They ran as expected.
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
- **Fault 1** is narrower in the tool as it is than in the list's first
  words, as above.
- **Q4's rule let two weak catches count.** It did not say that a case
  which runs the unit tests is to be set apart, though it set `swift
  test` alone apart. Both numbers are given above as the rule gives
  them.
- **Q2 was not run again** on the whole set after the command case
  changed and two cases were added, as above.

## Known and not covered

From `ACCEPTANCE.md`:

- **No real package.** The four pull requests of
  `apple/swift-collections` are not in the set, since they need a clone
  of it. Step 9's runner of Phase 1 still runs them.
- **Not run on GitHub.** Whether a workflow runs the set on each pull
  request of this repository is the owner's to decide, now that the
  time is known.
- **What is expected was recorded from the tool.** Q1 ties 47 outputs
  to what earlier steps kept and checked, and Q4 shows that the set
  fails for ten faults of kinds that earlier steps found. Neither shows
  that an output is right where no earlier step looked.
- **One toolchain.** The expected files are of Swift 6.4.2. With
  another release a difference may be the compiler's and not the
  tool's. The runner says so in a line when the release is another.

Found in this step:

- **Faults 8 and 10 are caught by one case only**, `accept.py`, which
  is one command with many checks: its line in the set says only that
  it ended with 1, and its own log says which check failed.
- **Ten faults are ten.** The set was not tried against any other.
- **The comparison is of bytes**, so a change to the tool that is meant
  to change an output makes its cases differ until `record` is run and
  the difference read in `git diff`. Nothing but that reading tells a
  meant difference from a fault.

## What decides

By the rule in `ACCEPTANCE.md`:

- Q1 has no difference that no report accounts for, so its line does
  not apply.
- Q4 misses no fault by its rule: 10 of 10. Its line on added cases was
  written for a fault that is missed; the two cases here were added for
  weak catches, and the report says which and why.
- Q6 passes, so its line does not apply.
- Q2 passes, for the set as it was at 95859f0.
- Q3, read as written, is not met, and the rule's line for it says that
  the set cannot be relied on yet. What is not met is the expectation's
  own sentence, which was wrong, and not something the set did: no case
  was reported as expected that did not run.
- So "all pass" is not met as written. With Q3's sentence read as what
  it was for, all eight pass, and the rule then says that the set is
  what a later step is checked with, starting with the next,
  fail-before by itself. Which reading stands is the owner's to say.

## Reproducing

```sh
swift build -j 4
python3 regression/run.py run --tool <swift-mutator>   # 12 to 14 minutes here
python3 experiments/phase4-step1/q1.py                 # writes runs/q1.json from files
```

For a fault of Q4, in a worktree of the commit that added `faults/`:
`git apply experiments/phase4-step1/faults/<patch>`, `swift build -j
4`, then the command `runs/q4.json` gives for that fault.
