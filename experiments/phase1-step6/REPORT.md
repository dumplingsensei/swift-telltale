# Phase 1, step 6: fail-before reads the test runner's own report

Run on 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64, four build
jobs. What this step had to show was fixed in `ACCEPTANCE.md` before the
code was written, with what a look at `--xunit-output` had shown.

## Result

**X1 to X13 pass**, with the tool as it stands after one review. Three
things have to be said with that:

- They passed on the first run too, and the version that passed could be
  moved by a printed line in a way these checks did not try. A review
  showed it. See "What the review found".
- **A sentence of `ACCEPTANCE.md` on the design was wrong.** It makes the
  console's word that a test was skipped part of the test's outcome, and
  has two runs compared by outcomes. Built so, a printed line could make
  two runs read alike that were not. Now two runs are compared by their
  report files alone.
- **One thing it says was seen is too wide.** When Swift Testing's process
  dies, its report is not always absent: it can also be there and cut
  off. Both are handled the same.

| Expectation | Result | Evidence |
|---|---|---|
| X1. swift-collections #888 | pass | `testsNotice`. Without the change exactly the two tests Phase 0 recorded fail, of 58 |
| X2. swift-collections #885 | pass | `testsNotice`. Without the change exactly the two tests Phase 0 confirmed fail, of 129, and every other test is reported. Step 5 had one cut short and 67 not run |
| X3. swift-collections #825 | pass | `noTestNotices`, 36 tests |
| X4. swift-collections #827 | pass | `doesNotBuildWithoutIt`, with the compiler's error in a test file of the target |
| X5. What a test prints | pass | With tests that print the runner's lines: `noTestNotices` where no test notices the change, and `testsNotice` with exactly the two tests that do. Step 5's tool, on the first of those commits, gives `notDeterminable`: it takes the printed lines for failures of a run that ended with status 0. A printed line that says the one witness was skipped gives `notDeterminable`, where the two report files have that test as passed and then as failed |
| X6. A test process that dies | pass | An XCTest test that dies is named as failing, and the six others are reported. When Swift Testing's process dies: `notDeterminable`, its four tests in no report, XCTest's three reported |
| X7. Two Swift Testing tests of one name | pass | `testsNotice` with `NewTests.First/same()` and not `NewTests.Second/same()` |
| X8. A test that skips itself | pass | `notDeterminable`, naming the test. SwiftPM's report file has it as it has the tests that passed |
| X9. Step 5's made cases | pass | The five give step 5's results, with its reasons |
| X10. What is undone is what is said | pass | 15 of 17 cases undid something, each exactly the files it lists |
| X11. Nothing private in the outputs | pass | 17 outputs hold none of this machine's folders or names |
| X12. The other check still holds | pass | 130 unit tests; `telltale mutants` gives what step 4 recorded for both packages, mutant by mutant |
| X13. The receipt reads the new output | pass | Phase 2's R2 to R10 give what they gave (R9 fails, as it did and for the reason it did). R1: the mutation section of `receipt.json` is the recorded one; the other section names the two tests of X2 |
| Added after review | pass | A test that passes with the change and skips itself without it: `noTestNotices`. `@flags.args` as a test argument: refused, exit status 2, nothing built |

`acceptance.json` holds the evidence and `outputs/` the tool's JSON for the
17 fail-before cases.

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
- **A file has to be what those two writers are known to write**: UTF-8,
  the elements they use and no other, no document type, and totals that
  are numbers and equal what is in the file. Else nothing is read from it,
  and the result is `notDeterminable` with the reason.
- **The console is read for one thing, and only of the run with the
  change.** SwiftPM's file has a test that skipped itself as it has one
  that passed. XCTest's own line that a test was skipped is on the
  console, and a test of which the console has that line is taken out of
  those that passed with the change: it is no witness, and it does not
  count as a touched test that ran. A printed line can do that to a test
  too. That is all the console does. Whether the two runs are the same is
  a matter of their files.
- **An entry is a test function, and entries are counted.** Swift Testing
  gives two functions that differ in their parameters' types one name. A
  name is a witness if every entry of it passed with the change, it has
  as many entries without, and one of those failed.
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
  named.** That process writes its report as it ends, so there is none,
  or one that is cut off. Step 5 named the test that had started and not
  ended, from the console. Now the result is `notDeterminable`, unless
  some XCTest test fails too.
- **An XCTest test that passes with the change and skips itself without
  it is not seen to differ.** The two files have it alike. The result is
  `noTestNotices`, which is true as far as it goes: no test fails without
  the change. Step 5 read the skip from the console and gave
  `notDeterminable`. So did this step's first version, and that is what
  a printed line could undo.

## What the review found

One review, by a second model, of the first version. Nine findings, each
checked against the code.

1. **A printed line could make two runs read alike.** A test passes with
   the change and skips itself without it: `notDeterminable`. If the run
   with the change also prints XCTest's line that this test was skipped,
   both runs had it as skipped, and the result was `noTestNotices`. The
   console's word had been mixed into the outcomes that are compared, so
   one printed line could cancel a true one. Now it is kept beside them
   and only takes tests out, and the comparison is of the files. The cost
   is the second point under "Less than step 5 gave".
2. **`@file` as a test argument.** `swift test` reads more arguments from
   such a file after the tool has looked at them, and the file can be one
   the change touched. The review moved the report elsewhere with one,
   and got `doesNotBuildWithoutIt` from one that the undoing had changed.
   An argument that starts with `@` is now refused.
3. **A Swift Testing test with arguments is one entry**, however many
   arguments it ran with. A test that runs with fewer arguments without
   the change, none of which fails, reads the same in both files. Not
   changed: the file does not have it. It is under "Limits".
4. **Totals that do not fit were read, and one stopped the tool.** A
   count that was not a number was taken for zero, a hundred failures
   were accepted with one written, a testcase could be failed and skipped
   at once, a document type was not seen in a file of another encoding,
   and a count too large for a number ended the tool with no output. All
   are refused now, and the file's failures have to equal what is written
   in it. None of these is a file either writer writes.
5. **Two entries of one name.** One of two failing was no witness, and
   two failures for one entry with the change was one. Entries are now
   counted, as above.
6. **A build plugin can print "Build complete!"**, and the tool then says
   the build completed when it did not. The result is `notDeterminable`
   either way. The line now has to be the whole line as SwiftPM writes it,
   which a plugin can still write.
7. **A report left at the path before the run was read** if the run
   itself wrote none. What is at the path is now removed first. A run
   stopped at the time limit is no longer read at all. Not changed: a
   test that fails, in a run where another report is missing, is still a
   witness, and the count of tests in no report says the rest.
8. **The receipt took a fail-before result whose counts do not fit**, such
   as more tests passed than there were. It refuses one now. Its own
   schema is `telltale.receipt/1`, since its fields changed with `/1` of
   the check's.
9. **Three checks showed less than the report said.** X5d did not look at
   the report of the run without the change; X5c passed for any result of
   step 5's tool but one; X13 compared R9 by its result and not by its
   reason. Each now does.

Added to the runs after the review: the case of finding 1 without the
printed line, and `@flags.args`.

## Limits

- **A test that sets out to deceive still can.** Swift Testing's report is
  written by the process its tests run in. A test there can end the
  process with a status of its choosing, or write the file. And a test
  that keeps XCTest's line about its skipping off the console is counted
  as passed: the review did it by pointing the test's output elsewhere
  before it skipped. What this step closes is a test that prints.
- **How many arguments a Swift Testing test ran with is not compared.**
  The report has one entry for the function.
- **The tests are not run as the project runs them.** Each XCTest test has
  a process of its own. A test that leans on another having run before it
  in the same process fails with the change, and then nothing is judged.
  Swift Testing still runs its tests side by side in its one process, as
  it does by default.
- **`--parallel`, `--no-parallel`, `--num-workers`, `--xunit-output` and
  `@file` are refused as test arguments**, so a large test suite cannot be
  given more workers. Other arguments that change how tests run are passed
  on: `--disable-swift-testing` leaves XCTest's tests to decide alone, and
  `--maximum-repetitions` repeats Swift Testing's.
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
    crash-swift-testing same-name skips-itself skips-without failing-with tests-not-run added-file tests-only \
    one-left-out
python3 experiments/phase1-step6/accept.py run 888 885 825 827
python3 experiments/phase1-step6/accept.py run mutants-fixture mutants-early
python3 experiments/phase1-step6/accept.py old
python3 experiments/phase1-step6/accept.py check
```

It needs the clone of swift-collections under `.work/trial/` and the
SwiftMutator binary, as step 5 did. `old` makes a worktree of this
repository at `698c967`, under `.work/step6/old`, and builds step 5's tool
there.
