# Phase 1, step 8: the tests of a touched test target, from `swift test list`

Run on 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64, four build
jobs. What this step had to show was fixed in `ACCEPTANCE.md` before the
code was written.

## Result

**L1 to L10 pass**, on the second run. On the first, L2 and L3 failed: see
"What failed first". The tool these results are of is the one after two
reviews of this step: see "What the review found" and "What a second
review found".

| Expectation | Result | Evidence |
|---|---|---|
| L1. The four pull requests | pass | #888 and #885 `testsNotice` with the two witnesses each had, #825 `noTestNotices` with 36 tests, #827 `doesNotBuildWithoutIt`. #825 touches a test file, and the 36 tests the list has of its target are the 36 of the report. The outputs for #885, #888 and #825 are the same bytes as step 6's |
| L2. A touched file of Swift Testing tests | pass | `noTestNotices`, 7 of 7 tests. Step 7's tool on that commit: `notDeterminable`, "which tests that file defines is not worked out" |
| L3. A Swift Testing test a filter leaves out | pass | `notDeterminable`: 2 of the 4 tests listed for the target did not pass, the first `NewTests.Second/prints()` |
| L4. Declarations the reading of text missed | pass | `notDeterminable`: 5 of the 8 tests listed for the target did not pass. The list has each of the five, and the report of the run with the change has none of them |
| L5. A test case class nested in a type | pass | `notDeterminable`, naming `-[LibTests.Outer.Inner testNested]` |
| L6. Step 7's made cases | pass | As step 7 had them. Where a reason was of a touched file's tests it names the target and the test |
| L7. Undone as said, nothing private | pass | 23 of 28 cases undid something, each exactly the files it lists. 28 outputs hold none of this machine's folders or names |
| L8. The other check | pass | `telltale mutants` gives what step 4 recorded for both packages |
| L9. The receipt's checks | pass | W1, W2, W3 and W5 of step 2 of Phase 2 |
| L10. The unit tests | pass | 136 tests in 17 suites |

`acceptance.json` holds the evidence and `outputs/` the tool's JSON for the
28 fail-before cases.

## What was built

Where a change touches a file of a test target, fail-before asks

    swift test list --skip-build <the user's arguments, but for --filter, --skip, --test-product, a verbosity and a switch that turns a test library off>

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
  test is the same in both but for `/` and `.` between its parts. A name
  in backticks can have either in it. Two tests of one name have the place
  they are written at behind the name, which is taken off.
- The list takes about 2 s on swift-collections, where it has 1158 tests.

The list is looked at on the way to `noTestNotices` only. A witness is
found before it and does not need it. The comparison of the two runs and
the output's schema are as they were. Which changes are judged at all did
change, by the two reviews below.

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

## What the review found

One review, by a second model, of this step and of the rework before it,
on ordinary packages only. Seven findings, each held against the code.

1. **A test inherited from a support library was still a witness**
   where the file with the test method names neither XCTest nor Testing,
   and another file of its target imports XCTest. The rework before this
   step looked at the undone file alone. Now the whole target of an
   undone file is looked at: if any of its sources has test code, the
   change is not judged. The added case had `testsNotice` for a test whose
   expected value the change had rewritten, and has `notDeterminable`.
   This takes back what the rework before had given: a test in a library
   file the change does not touch stops the judging again, if the change
   touches another file of that library.
2. **With `--disable-swift-testing`, a Swift Testing test the change
   added was not in the list**, since the switch went to the list too, and
   the result was `noTestNotices`. This step brought that in. The list is
   now asked for without such a switch, so it is of every test, and the
   added case has `notDeterminable`: 4 of the 4 tests of the target did
   not pass.
3. **A Swift Testing name in backticks with `.` or `/` in it** was cut at
   those, and a package with one got `notDeterminable` for nothing. Names
   are split outside backticks now.
4. **A test case class renamed with `@objc(...)`** stops `noTestNotices`
   though it ran. Known, and under step 7's limits.
5. **A comment that names `XCTestCase`** made a file one with test code
   in it, and the reason said so as a fact. A comment line is no longer
   looked at, only Swift files are, and the reason says what was seen.
6. **A Swift Testing test with fewer arguments without the change** reads
   the same. Known.
7. **Reasons that said more than was seen**: a list that did not finish
   was said to have ended with a status, and an output that stopped
   before anything was undone could say of a file that it was put back.
   Both put right.

It also found five checks of this step's runner that showed less than
the report said, and four are stricter now: L1 holds the tests of the
list against those of the report by name, L4 looks that the five did not
run, L6 has step 7's checks of the printed skip again, L10 needs more than
a hundred tests to have passed. Not changed: L5 passes by the rule of step
7 for a test XCTest said nothing of, before the list is looked at.

## What a second review found

Asked for by the owner, of the rework above, on ordinary packages. Six
findings.

1. **A test in an Objective-C support target was a witness**, though the
   change had rewritten what it expects. The rework above had stopped
   looking at files that are not Swift, to leave a README alone, and so
   had brought this in. Files of the C family are looked at again.
2. **Test code over two targets.** A class that imports XCTest in one
   library, and a class that inherits from it with the test method in
   another, which depends on the first. The change rewrote the method, and
   the test was a witness. Now the target of an undone file is looked at
   with every target of the package it depends on. An added case shows
   it.

   Not taken up, of the same finding: a library with a value that test
   code in another library takes for what it expects. Undone, the tests
   fail, and they are reported as noticing the change. That is what
   happened: a file that is no test's was put back and a test failed. The
   tool does not know which values are expectations. It is under "Limits".
3. **A fixture that a test reads, kept outside the test target's folder**,
   is undone as any file that is no test's, and the test that reads it is
   then a witness of a change to its own fixture. Right, and older than
   this step. Not changed here: what to do with a changed file that
   belongs to no target is a question of what the check is of, and it is
   put to the owner. It is under "Limits" and in the plan's open list.
4. **A Swift Testing test with fewer arguments without the change** reads
   the same. Known.
5. **A file in the folder of two targets was taken for one of them**, and
   a package with such a layout was stopped for test code in a target the
   file is not of. A file is a target's now only if it is that target's
   source, or in the folder of that target and no other.
6. **Counts without what they are of.** The summary said "1 fail" of two
   tests of one name, beside a count of tests by entry. It says "counted
   by name" now. And a reason gave a number of files with test code, with
   no whole: it gives it of the files to undo.

Also from it: the list was narrowed by `--test-product`, which is taken
off now. An output said of files that they were put back when it had
stopped before putting anything back: now it says so only once the commit
without the change is checked out. A block comment or a string that names
XCTest still makes a file one that is taken for test code, and the reason
says what was seen and not more.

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
  by `swift test --parallel`. A package with one gets no `noTestNotices`
  unless a filter leaves that test out and its target is not touched.
  That is `swift test`'s doing. A report for upstream is written and
  waits for the owner.
- **A change that undoes a source file of a target with test code in it,
  or of a target that depends on one, is not judged.** A library with one
  test declared in it is such a target. So is one with a block comment or
  a string that names XCTest: the test is on the text.
- **A changed file that is no target's is undone**, whatever it is: a
  README, a script, a fixture a test reads from outside its own folder.
  For the last, the test that reads it fails without the change and is
  reported as noticing it. Open, for the owner.
- **A library with a value that tests take for what they expect** is code
  like any other. A change to that value is noticed by those tests, and
  is reported so.
- **Test code in another package** that a target depends on is not
  looked at.
- The limits of step 7 that are not of the scan stand.

## Reproducing

```sh
swift build -j 4
python3 experiments/phase1-step8/accept.py run unit printed-quiet printed-noticed printed-skip crash-xctest \
    crash-swift-testing same-name skips-itself skips-without skips-without-printed exits-early \
    split-declaration tests-in-library st-touched st-left-out odd-declarations nested-class st-switched-off \
    inherited-in-support inherited-across-targets failing-with tests-not-run added-file tests-only one-left-out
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
