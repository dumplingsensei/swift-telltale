# Phase 1, step 8: the tests of a touched test target, from `swift test list`

Run on 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64, four build
jobs. What this step had to show was fixed in `ACCEPTANCE.md` before the
code was written.

## Result

**L1 to L10 pass**, on the second run. On the first, L2 and L3 failed: see
"What failed first".

| Expectation | Result | Evidence |
|---|---|---|
| L1. The four pull requests | pass | #888 and #885 `testsNotice` with the two witnesses each had, #825 `noTestNotices` with 36 tests, #827 `doesNotBuildWithoutIt`. #825 touches a test file, and the list has 36 tests of its target. The outputs for #885, #888 and #825 are the same bytes as step 6's |
| L2. A touched file of Swift Testing tests | pass | `noTestNotices`, 7 of 7 tests. Step 7's tool on that commit: `notDeterminable`, "which tests that file defines is not worked out" |
| L3. A Swift Testing test a filter leaves out | pass | `notDeterminable`: 2 of the 4 tests listed for the target did not pass, the first `NewTests.Second/prints()` |
| L4. Declarations the reading of text missed | pass | `notDeterminable`: 5 of the 8 tests listed for the target did not pass. The list has each of the five |
| L5. A test case class nested in a type | pass | `notDeterminable`, naming `-[LibTests.Outer.Inner testNested]` |
| L6. Step 7's made cases | pass | As step 7 had them. Where a reason was of a touched file's tests it names the target and the test |
| L7. Undone as said, nothing private | pass | 22 of 25 cases undid something, each exactly the files it lists. 25 outputs hold none of this machine's folders or names |
| L8. The other check | pass | `telltale mutants` gives what step 4 recorded for both packages |
| L9. The receipt's checks | pass | W1, W2, W3 and W5 of step 2 of Phase 2 |
| L10. The unit tests | pass | 135 tests in 17 suites |

`acceptance.json` holds the evidence and `outputs/` the tool's JSON for the
25 fail-before cases.

## What was built

Where a change touches a file of a test target, fail-before asks

    swift test list --skip-build <the user's arguments, but for --filter, --skip and a verbosity>

in the clone it has just built and tested. For each test target with a
touched file, every test the list has for that target has to be among
those that passed with the change, as often as it is listed. If not, the
result is `notDeterminable`, and the reason gives the target, how many of
its listed tests did not pass, and the first of them by name.

- **By target, not by file.** The list does not say which file a test is
  in.
- **The text of a test file is no longer read.** The scan for `func
  test…` is gone, and with it the rule that a touched file of Swift
  Testing tests is never judged.
- **A name in the list is matched to its name in the reports.** An XCTest
  test `Module.Class/method` is `-[Module.Class method]`. A Swift Testing
  test is the same in both but for `/` and `.` between its parts.
- The list takes about 2 s on swift-collections, where it has 1158 tests.

Nothing else changed: not the witnesses, not the comparison of the two
runs, not the output's schema.

## What failed first

**L2 and L3, for a thing the look beforehand had missed.** The tool adds
`--verbose` to the user's arguments, so that a test run names each test.
With a verbosity, `swift test list` puts the place a Swift Testing test is
written at behind its name: `NewTests.First/extra()/NewTests.swift:5:4`.
The look at the list before this step was without one. So no Swift Testing
test of the target was found in the list, and both cases gave
`notDeterminable`, "swift test lists no test of its target". That was the
safe way to be wrong, and it was wrong.

The list is now asked for without a verbosity, and a line in the longer
form is read too.

## What is different from step 7

- **A change that touches Swift Testing tests can give `noTestNotices`.**
  That was open since step 5.
- **A test of a touched target that did not pass stops `noTestNotices`
  wherever in the target it is.** Before, only a test of a touched file
  did. So a package that runs part of a test target the change touches,
  or has a test there that skips itself, now gets `notDeterminable` where
  it could have got `noTestNotices`. This is the price of not reading
  text.
- **The reason names the target and the test**: "the change touches
  Tests/LibTests/LibTests.swift, and 1 of the 4 tests swift test lists for
  its target LibTests did not pass with the change (the first is
  -[LibTests.LibTests testLater])".
- One more command is run, and only where a test file is touched.

## Limits

- **By target is coarser than by file**, as above. With a verbosity the
  list does give the file of a Swift Testing test, by its name without
  its folder. That is not used: XCTest's tests have none.
- **The list is `swift test`'s own, and is trusted.** A test it does not
  list is not held to have run.
- **Something written to standard output while the tests are listed** can
  read as a test. A line that names no test of the touched target changes
  nothing, and one that does can only stop `noTestNotices`.
- **An argument that `swift test list` does not take** stops
  `noTestNotices` for a change that touches tests, with the reason. None
  was met: the four pull requests pass package traits.
- **A test case class nested in a type** is in the list and is never run
  by `swift test --parallel`, so a package with one never gets
  `noTestNotices`. That is `swift test`'s doing. A report for upstream is
  written and waits for the owner.
- The limits of step 7 that are not of the scan stand.

## Reproducing

```sh
swift build -j 4
python3 experiments/phase1-step8/accept.py run unit printed-quiet printed-noticed printed-skip crash-xctest \
    crash-swift-testing same-name skips-itself skips-without skips-without-printed exits-early \
    split-declaration tests-in-library st-touched st-left-out odd-declarations nested-class failing-with \
    tests-not-run added-file tests-only one-left-out
python3 experiments/phase1-step8/accept.py run 888 885 825 827
python3 experiments/phase1-step8/accept.py run mutants-fixture mutants-early
python3 experiments/phase1-step8/accept.py old
python3 experiments/phase1-step8/accept.py check
```

About fifteen minutes in all. It needs the clone of swift-collections under
`.work/trial/` and the SwiftMutator binary, as step 5 did. `old` makes a
worktree of this repository at `688621d`, under `.work/step8/old`, and
builds step 7's tool there. Step 7's runner checks reasons in the form
they had before this step, and so passes only with the tool of the commit
its `acceptance.json` names.
