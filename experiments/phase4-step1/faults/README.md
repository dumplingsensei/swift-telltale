# The ten faults of Q4

Each patch puts one fault into the tool, as Q4 of `../ACCEPTANCE.md` lists
them. They were written, and committed, before any case of the set or the
unit tests ran with one of them in. Each was only built first, to see that
it compiles.

A patch is the output of `git diff` in a checkout of the commit that adds
this folder's patches, and goes in with `git apply <patch>` at that commit.
Each is the smallest change found that makes the tool do the wrong thing
the list names, at the place where an earlier step put it right. None
changes a string only. Which cases differed with each fault is in
`../runs/q4.json`, written after the runs.

| Patch | The fault, in ACCEPTANCE.md's words | File and function changed | What once put it right |
|---|---|---|---|
| `01-skips-not-read.patch` | fail-before takes an XCTest test that skipped itself for one that passed: the console's lines of skips are not read. | `Sources/TelltaleCore/TestReport.swift`, `TestReport.read(at:console:)`: `saidSkipped` is no longer filled. | Step 6 of Phase 1 took a test of which the console has XCTest's line that it was skipped out of those that passed; step 7 of Phase 1 compares those lines in both runs (`experiments/phase1-step6/REPORT.md`, `experiments/phase1-step7/REPORT.md`). |
| `02-touched-target-not-asked.patch` | fail-before does not ask that every test of a touched test target passed with the change. | `Sources/TelltaleCore/FailBefore.swift`, `FailBeforeRun.compare(...)`: the check that each test `swift test list` gives for a touched test target passed with the change is taken out. The list is still asked for. | Step 5 of Phase 1 and its review ("every test that a touched test file defines passed"); step 8 of Phase 1 asks `swift test list` for the tests (`experiments/phase1-step5/REPORT.md`, `experiments/phase1-step8/REPORT.md`). |
| `03-no-target-file-undone.patch` | fail-before undoes a changed file that is no target's. | `Sources/TelltaleCore/FailBefore.swift`, `plan()` inside `FailBeforeRun.run()`: a file of `.noTarget` is undone as a file of a target that is not a test target is, and is not kept. | Step 9 of Phase 1, "a changed file that is no target's is kept" (`experiments/phase1-step9/REPORT.md`). |
| `04-target-with-test-code-judged.patch` | fail-before judges a change that undoes a file of a target with test code in it. | `Sources/TelltaleCore/FailBefore.swift`, `plan()` inside `FailBeforeRun.run()`: the look at the other sources of the undone file's target, and of the targets it depends on, is taken out. A file that itself imports XCTest or Testing still stops the judging. | Step 8 of Phase 1: its first review's finding 1 (the whole target of an undone file is looked at) and its second review's finding 2 (with the targets it depends on) (`experiments/phase1-step8/REPORT.md`). |
| `05-ended-early-taken-as-passed.patch` | fail-before takes an XCTest test whose process ended early with the change for one that passed with it. | `Sources/TelltaleCore/TestReport.swift`, `TestReport.passed`: an XCTest test no longer needs XCTest's line that it passed to count as passed. | Step 7 of Phase 1, its review's finding 3: "an XCTest test passed with the change only if XCTest said so" (`experiments/phase1-step7/REPORT.md`). |
| `06-no-line-coverage.patch` | `telltale mutants` does not use line coverage: a change on a line no test ran is "survived". | `Sources/TelltaleCore/MutantsRun.swift`, `MutantsRun.run()`: the judgements are given without `CoverageCheck.applying`. Coverage is still read and recorded in the output. | Step 4 of Phase 1, line coverage (`experiments/phase1-step4/REPORT.md`, C1). |
| `07-timeout-killed.patch` | `telltale mutants` calls a change whose run timed out "killed". | `Sources/TelltaleCore/Verdict.swift`, `Judge.judge(...)`, the case `"timeout"`. | Rule 2 of the plan as step 2 of Phase 1 set it out: timeouts are "not determinable" (`experiments/phase1-step2/REPORT.md`); step 3 of Phase 1 and its review's finding 7 on a failed run that ended at the time limit (`experiments/phase1-step3/REPORT.md`). |
| `08-backtick-by-character.patch` | The receipt counts a backtick by Swift character and not by Unicode scalar when it makes a code span. | `Sources/TelltaleCore/Receipt.swift`, `Receipt.code(_:atMost:)`: the longest run of backticks is counted over the text's characters. | Step 5 of Phase 3, its review's finding 1 (`experiments/phase3-step5/REPORT.md`). |
| `09-mixed-line-not-determinable.patch` | The receipt sorts a line with a change no test noticed and a change not determinable as not determinable. | `Sources/TelltaleCore/Receipt.swift`, `Receipt.init(mutants:failBefore:)`, where each line is sorted: a line with a change that is not determinable is no longer unnoticed. | Step 1 of Phase 2 set the rule that a line is as its worst change, unnoticed before not determinable; its review's finding 2 was of such a line (`experiments/phase2/REPORT.md`). No report says the sorting itself was once wrong. |
| `10-fork-commit-not-checked.patch` | `action/fork-outputs.py` does not ask that the fork's files are of the run's head commit. | `action/fork-outputs.py`, `member(archive, name, head)`: the check of the member's `commit` is taken out. | Step 9 of Phase 3: K4's case "a member with another commit", and G3's pull request from a fork whose workflow writes the base commit into the files (`experiments/phase3-step9/REPORT.md`). |

## Not written as the list describes it

- **Fault 1.** The patch makes the list's second clause true: the
  console's lines of skips are not read. In the tool as it is, the first
  clause does not follow from it: a test that truly skipped itself is
  still not counted as passed. Since step 7 of Phase 1 an XCTest test
  also needs XCTest's line that it passed, which is fault 5's place, and
  a test that skipped itself has no such line; it is taken for one of
  which XCTest said nothing. `fail-before/skips-without`, the case of
  that shape, is as expected with this fault in. What this fault does
  take for passed is a test of which the console has both lines, as when
  a test prints XCTest's line of a skip of another test that passed
  (`printed-skip`, `skips-without-printed`). So the patch is not the
  smallest change that makes the tool do what the list's first clause
  names, as the paragraph at the top says of each patch: no single place
  does that. The results of the first round are as they were recorded.

Of the ten faults as the list words them, 9 of 10 were produced by their
patch, all but fault 1, and 10 of 10 patches made a case differ.

## Outside the ten: patches 01 and 05 together

After the outside review of this step, one more run was made that is not
of the list and is not counted in its n of 10: patches 01 and 05 applied
together, at the commit of the runner's and q1.py's fixes, so that skips
are not read and an XCTest test needs no line from XCTest that it passed.
The two apply together. Of the 34 cases of fail-before, 5 differ:
`printed-skip` and `ends-early-with-the-change` give `testsNotice`, as
with fault 1 and fault 5 alone; `skips-itself`, `skips-without-printed`
and `nested-class` count 7 tests passed where 6 are expected, and
`skips-itself` gives another reason. In `skips-itself` a test that
skipped itself is so counted among those that passed, but its result is
still `notDeterminable`. `skips-without` is as expected: a check of step
7 of Phase 1 compares what the console says of each XCTest test in the
two runs. `swift test -j 4` alone fails. The record is the part "outside
the ten" of `../runs/q4.json`.

## Where a fault reads differently in the tool as it is

- **Fault 2.** The list of a touched test target's tests is still asked
  for, and a run where it cannot be had, or has no test of the target,
  is still not judged. Only the check that each listed test passed is
  gone.
- **Fault 6.** Coverage is still read, and each mutant's `ranInBaseline`
  is still written. A survivor whose line did not run stays "survived"
  where it was "not reached".
