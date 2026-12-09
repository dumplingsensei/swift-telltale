# Phase 1, step 6: fail-before reads the test runner's own report

Written on 2026-12-09, before the code. If an expectation below turns out to
be wrong, the report says so. It is not changed here after the fact.

## Why

Step 5's `telltale fail-before` reads the console to learn which tests
failed. A test can print a line that reads like the test runner's, and a
review of step 5 made a test read as failed and as cut short that way. Step
5's report named this as the first thing to change in the check: read the
report the runner writes itself, `swift test --xunit-output`, as Phase 0's
harness did.

## What was looked at first

A throwaway package was run on Swift 6.4.2 (Xcode 27.2) to see what
`--xunit-output` gives. Nothing of the tool was written for it. What it
showed, and what the design below rests on:

1. Without `--parallel`, `swift test` writes no report of XCTest tests at
   all. With it, each XCTest test runs in a process of its own, and the
   report has one entry for each, which says whether that process ended
   well.
2. So a crash in an XCTest test is that test's failure, and the other tests
   still run.
3. That report does not tell a test that skipped itself from one that
   passed.
4. Swift Testing writes a second file, `<name>-swift-testing.xml`, itself.
   An entry has the module, the suite and the function, so two tests of one
   name in two suites are two entries. A test with arguments is one entry.
   A skipped test is marked.
5. If the process that runs Swift Testing's tests dies, that file is not
   written at all.
6. With `--parallel`, what a test that passes prints is shown only with
   `--verbose`. XCTest's own line for a skipped test is then there.
7. Lines a test prints that read like the runner's are in neither file.

## What is to be built

`telltale fail-before` runs both of its test runs with `--parallel
--num-workers 1 --xunit-output <a file in its work folder>`, and reads from
the two report files which tests there are and which failed.

- One worker, so that one test process runs at a time. Tests that are not
  safe to run side by side could fail without the change for that reason
  alone, and a failure without the change is what this check reports.
- A test is named `-[Module.Class method]` if XCTest's, as before, and
  `Module.Suite/function(labels:)` if Swift Testing's.
- **The outcome of a test** is: failed, if its report says so. Else
  skipped, if its report says so, or, for an XCTest test, if the console
  holds XCTest's line that it was skipped. Else passed.
- So the console can still take a test out of those that passed. It cannot
  make a test fail, and it cannot make a failed test pass.
- A report file has to be well formed, and its totals have to fit its
  entries. If not, nothing is read from it.
- `--no-parallel` and `--xunit-output` are refused as test arguments, as
  `--parallel` and `--num-workers` already are.

The results are step 5's four, decided as follows.

| Result | When |
|---|---|
| `testsNotice` | Some test that passed with the change is failed in a report without it, and the test command failed |
| `noTestNotices` | The test command ended well; the same report files as with the change, and in them the same tests with the same outcomes; and step 5's condition on test files the change touched |
| `doesNotBuildWithoutIt` | No report was written, the test command failed, and the build did not say it was complete. As step 5 |
| `notDeterminable` | Anything else, with the reason |

"Cut short" is no longer a kind of its own. For XCTest it is a failure of
the test that died. For Swift Testing there is no report to read: see X6.
A test that passed with the change and is in no report without it is
counted as not reported, and is a witness of nothing.

The output's schema becomes `telltale.failBefore/1`. `telltale receipt`
reads that one, and no longer `/0`.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed.

X1 to X4 are step 5's four pull requests of apple/swift-collections, with
the same commits, package traits and test filter, and Phase 0's record of
each in `experiments/phase0/results.jsonl`.

**X1. #888.** `testsNotice`. The tests that fail without the change are
exactly `-[ContainersTests.Container_SpanwiseZip_Tests test_earlyExitWithinSpan]`
and `-[ContainersTests.Container_SpanwiseZip_Tests test_spanLayouts]`, of 58
that passed with it. None is not reported.

**X2. #885.** `testsNotice`. The tests that fail without the change are
exactly `test_isEqual` and `test_isStrictSubset` of
`BitCollectionsTests.BitSetCountedTests`, the two Phase 0 confirmed, of 129
that passed with it. None is not reported: step 5 had one test cut short
and 67 not run behind it, and here each test has a process of its own.

**X3. #825.** `noTestNotices`, with 36 tests.

**X4. #827.** `doesNotBuildWithoutIt`, with the compiler's errors in a test
file of `BasicContainersTests`.

X5 to X8 are runs on a package made for them, with XCTest tests and Swift
Testing tests.

**X5. What a test prints.** One test prints, to standard output and to
standard error, lines that read like the runner's: that another XCTest
test failed, that another started and did not end, that a Swift Testing
test failed, and that the one test which notices the change passed.

- *a.* With a change no test notices: `noTestNotices`.
- *b.* With a change that one XCTest test and one Swift Testing test
  notice: `testsNotice`, with exactly those two.
- *c.* The tool as step 5 left it (commit `698c967`), on the commit of
  *a*, does not give `noTestNotices`. This shows that *a* is a case the
  old reading got wrong. If step 5's tool does give `noTestNotices`, X5
  shows nothing and fails.
- *d.* With a change that exactly one XCTest test notices, and a printed
  line that says this test was skipped: `notDeterminable`. A printed line
  can take a test out of those that count. It never gives `noTestNotices`
  or `testsNotice` where the reports do not.

**X6. A test process that dies.**

- *a.* Without the change an XCTest test dies. `testsNotice`, with exactly
  that test as failing, and none not reported.
- *b.* Without the change a Swift Testing test dies. `notDeterminable`,
  and the reason says that Swift Testing wrote no report. This is less
  than step 5 gave, which named the test as cut short from the console.

**X7. Two Swift Testing tests of one name**, in two suites, of which one
fails without the change: `testsNotice`, with exactly that one, named with
its suite.

**X8. A test that skips itself.** The change touches a test file and adds
to it an XCTest test that always skips itself, and no test notices the
change: `notDeterminable`, and the reason names that test. The report file
alone has that test as passed.

**X9. Step 5's made cases give step 5's results**: tests that fail with
the change, a touched test target that a filter leaves out, a touched test
file with one test left out, an added file, and a change of tests only.

**X10. What is undone is what is said**, as F6 of step 5, in every case
that undoes anything.

**X11. Nothing private in the outputs**, as F7 of step 5.

**X12. The other check still holds.** The unit tests pass, and `telltale
mutants` gives what step 4 recorded for its two packages.

**X13. The receipt reads the new output.** With this step's outputs for
#885 and #888 in place of step 5's, Phase 2's checks R2 to R10 give what
they gave. R1 gives what it gave for the mutation section, and its section
on fail-before says: tests fail without the change, the two tests of X2
named, none not reported.

## What decides

All pass: fail-before no longer takes a printed line for a test's outcome,
and that limit of step 5 is closed.

X1 to X4 differ from Phase 0 in the result: stop. One of the two is wrong
about a pull request, and that has to be settled by hand first.

Anything else fails: fix and run again, and say in the report what failed
first.

## Known beforehand, and not covered

- **A test that sets out to deceive still can.** Swift Testing writes its
  report from the process its tests run in, and a test there can end the
  process, or write the file. What this step closes is a test that prints.
- **Whether an XCTest test skipped itself is still read from the console**,
  because no report has it. A test that hides XCTest's own line is counted
  as passed.
- **Without the change, a Swift Testing process that dies names no test.**
- **The tests are not run as the project runs them.** Each XCTest test has
  a process of its own. A test that leans on another having run before it
  in the same process fails with the change, and then nothing is judged.
- **A change that touches a file of Swift Testing tests** still cannot
  give `noTestNotices`: which tests the file defines is not worked out.
- **The mutation check still reads the console**, its own baseline and the
  mutation tool's logs. That is another step.
