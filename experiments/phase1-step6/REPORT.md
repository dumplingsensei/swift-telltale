# Phase 1, step 6: fail-before reads the test runner's own report

Run on 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64, four build
jobs. What this step had to show was fixed in `ACCEPTANCE.md` before the
code was written, with what a look at `--xunit-output` had shown.

## Result

**X1 to X13 pass, on the first run of the checks.** Nothing failed first.

| Expectation | Result | Evidence |
|---|---|---|
| X1. swift-collections #888 | pass | `testsNotice`. Without the change exactly the two tests Phase 0 recorded fail, of 58 |
| X2. swift-collections #885 | pass | `testsNotice`. Without the change exactly the two tests Phase 0 confirmed fail, of 129, and every other test is reported. Step 5 had one cut short and 67 not run |
| X3. swift-collections #825 | pass | `noTestNotices`, 36 tests |
| X4. swift-collections #827 | pass | `doesNotBuildWithoutIt`, with the compiler's error in a test file of the target |
| X5. What a test prints | pass | With tests that print the runner's lines: `noTestNotices` where no test notices the change, and `testsNotice` with exactly the two tests that do. Step 5's tool, on the first of those commits, gives `notDeterminable`: it takes the printed lines for failures. A printed line that says the one witness was skipped gives `notDeterminable` |
| X6. A test process that dies | pass | An XCTest test that dies is named as failing, and the six others are reported. When Swift Testing's process dies: `notDeterminable`, its four tests in no report, XCTest's three reported |
| X7. Two Swift Testing tests of one name | pass | `testsNotice` with `NewTests.First/same()` and not `NewTests.Second/same()` |
| X8. A test that skips itself | pass | `notDeterminable`, naming the test. SwiftPM's report file has it as it has the tests that passed |
| X9. Step 5's made cases | pass | The five give step 5's results, with its reasons |
| X10. What is undone is what is said | pass | 14 of 16 cases undid something, each exactly the files it lists |
| X11. Nothing private in the outputs | pass | 16 outputs hold none of this machine's folders or names |
| X12. The other check still holds | pass | 128 unit tests; `telltale mutants` gives what step 4 recorded for both packages, mutant by mutant |
| X13. The receipt reads the new output | pass | Phase 2's R2 to R10 give what they gave (R9 fails, as it did). R1: the mutation section of `receipt.json` is the recorded one; the other section names the two tests of X2 |

`acceptance.json` holds the evidence and `outputs/` the tool's JSON for the
16 fail-before cases.

The four pull requests are one of each kind Phase 0 found, in one package,
as in step 5. That is what X1 to X4 cover.

## What was built

`telltale fail-before` now makes both of its test runs with

    swift test --parallel --num-workers 1 --xunit-output <file> <the user's arguments> --verbose -j <jobs>

and reads which tests there are and which failed from the two files that
writes. `TestReport` in `Sources/TelltaleCore/` does the reading.

- **SwiftPM's file, for XCTest.** With `--parallel`, SwiftPM runs each
  XCTest test in a process of its own and writes for each whether that
  process ended well. Without `--parallel` it writes no such file.
- **Swift Testing's own file**, beside the first, with `-swift-testing`
  in its name. An entry has the module and the suite.
- **A file has to be what those two writers are known to write**: the
  elements they use and no other, no document type, and totals that fit
  the entries. Else nothing is read from it, and the result is
  `notDeterminable` with the reason.
- **The console is read for one thing.** SwiftPM's file has a test that
  skipped itself as it has one that passed. XCTest's own line that a test
  was skipped is on the console, and a test of which the console has that
  line is taken out of those that passed. A printed line can do that to a
  test too. It cannot make a test fail, make a failed test pass, or add a
  test.
- **One worker.** One test process runs at a time. With more, tests that
  are not safe side by side could fail without the change for that reason
  alone, and a test that fails without the change is what this check
  reports.

The rest is step 5's: the two clones, the commit without the change made
from git's objects, and the condition on test files the change touched.

## What is different from step 5

- **A printed line is not a test's outcome.** That was the limit step 5's
  report put first. X5 is the same test code run by both tools.
- **A crash in an XCTest test is that test's failure**, and the tests after
  it run. Step 5 had it as "cut short" and the rest of the process as "not
  run". For #885 that is two tests named in place of one, and no test left
  out in place of 67. The two are the two Phase 0 found by running each
  alone.
- **A Swift Testing test is named with its suite.** The console gave the
  function's name only, so two tests of one name were one name twice.
- **"Cut short" is gone**, and "not run" is now "in no report".
- **The output is `telltale.failBefore/1`.** `telltale receipt` reads `/1`
  and refuses `/0`. Step 5's outputs in this repository are of `/0`, and so
  are the inputs of Phase 2's runner, which therefore runs as recorded only
  with the tool of the commit its `acceptance.json` names. X13 is those
  checks on receipts made from this step's outputs.
- **Each run takes a little longer**, since each XCTest test starts a
  process: 67, 96, 67 and 74 s for the four pull requests, where step 5
  took 62, 77, 65 and 65 s.
- The summary `telltale fail-before` prints says "Tests fail without the
  change" and "No test fails without the change", as the receipt does. It
  said "The tests notice the change".

## Less than step 5 gave

- **When Swift Testing's process dies without the change, no test is
  named.** That process writes its report as it ends, so there is none.
  Step 5 named the test that had started and not ended, from the console.
  Now the result is `notDeterminable`, unless some XCTest test fails too.

## Limits

- **A test that sets out to deceive still can.** Swift Testing's report is
  written by the process its tests run in. A test there can end the
  process with a status of its choosing, or write the file. And a test
  that keeps XCTest's line about its skipping off the console is counted
  as passed. What this step closes is a test that prints.
- **The tests are not run as the project runs them.** Each XCTest test has
  a process of its own. A test that leans on another having run before it
  in the same process fails with the change, and then nothing is judged.
  Swift Testing still runs its tests side by side in its one process, as
  it does by default.
- **`--parallel`, `--no-parallel`, `--num-workers` and `--xunit-output` are
  refused as test arguments**, so a large test suite cannot be given more
  workers.
- **The files' form was learned from one toolchain.** A toolchain that
  writes another element, or counts a suite's totals another way, gives
  `notDeterminable` for every project, with the reason. That is the side
  to fail on.
- **A change that touches a file of Swift Testing tests** still cannot
  give `noTestNotices`. With the suite in the report this could now be
  worked out, and is not yet.
- **The mutation check still reads the console**: its own baseline, and
  the mutation tool's log of each mutant. A test that prints can still
  move a mutant's verdict there.
- Still open from step 5: nothing narrower is tried when the change does
  not build without itself, and a witness is not run a second time.

## Reproducing

```sh
swift build -j 4
python3 experiments/phase1-step6/accept.py run unit printed-quiet printed-noticed printed-skip crash-xctest \
    crash-swift-testing same-name skips-itself failing-with tests-not-run added-file tests-only one-left-out
python3 experiments/phase1-step6/accept.py run 888 885 825 827
python3 experiments/phase1-step6/accept.py run mutants-fixture mutants-early
python3 experiments/phase1-step6/accept.py old
python3 experiments/phase1-step6/accept.py check
```

It needs the clone of swift-collections under `.work/trial/` and the
SwiftMutator binary, as step 5 did. `old` makes a worktree of this
repository at `698c967`, under `.work/step6/old`, and builds step 5's tool
there.
