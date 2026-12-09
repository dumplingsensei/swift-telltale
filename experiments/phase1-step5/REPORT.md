# Phase 1, step 5: fail-before in the tool

Run on 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64, four build
jobs. What this step had to show was fixed in `ACCEPTANCE.md` before the
code was written.

## Result

**F1 to F8 pass**, on the second run. On the first, F2 failed: see "What
failed first".

| Expectation | Result | Evidence |
|---|---|---|
| F1. swift-collections #888 | pass | `testsNotice`. Without the change exactly the two tests Phase 0 recorded fail, of 58 |
| F2. swift-collections #885 | pass | `testsNotice`. Without the change one test is cut short, one of the two Phase 0 confirmed, and 67 of 129 do not run |
| F3. swift-collections #825 | pass | `noTestNotices`. Without the change all 36 tests run and pass |
| F4. swift-collections #827 | pass | `doesNotBuildWithoutIt`, with the compiler's error in the test file Phase 0 named |
| F5. A package made for it | pass | Four runs: three end `notDeterminable` with the reason, one `doesNotBuildWithoutIt` |
| F6. What is undone is what is said | pass | In every case that undoes anything, the second clone differs from the commit in exactly the files the report lists |
| F7. Nothing private in the output | pass | Eight outputs hold none of this machine's folders or names |
| F8. Steps 3 and 4 still hold | pass | 96 unit tests; `telltale mutants` gives what step 4 recorded for both packages, mutant by mutant |

`acceptance.json` holds the evidence and `outputs/` the tool's JSON for the
eight fail-before cases.

The four pull requests are one of each kind Phase 0 found, in one package.
That is what this covers.

## What was built

`telltale fail-before --base <ref> [-- <swift test arguments>]`.

1. **With the change.** A clone at the commit, built from nothing and
   tested. If its tests do not pass, nothing is judged.
2. **Without it.** A second clone at the commit, in which every file the
   change touched is put back to what it was at the merge base. A file the
   change added is removed. Left as they are: files in a test target's
   folder, by `swift package describe`, and the package manifests. The tool
   then checks that the clone differs from the commit in exactly the files
   it meant to undo. Built from nothing and tested.
3. **The comparison**, test by test, by name. A test that passed with the
   change and has a failed outcome without it *fails without the change*.
   One that started without it and has no outcome is *cut short*. One that
   is not named at all *did not run*, and shows nothing.

| Result | When |
|---|---|
| `testsNotice` | At least one test fails or is cut short without the change |
| `noTestNotices` | Without the change the run is whole: every test of the first run, by name, with the outcome it had, and the test command ended with status 0 |
| `doesNotBuildWithoutIt` | Without the change no test started, and the log holds a compiler's error. The first five are given |
| `notDeterminable` | Anything else, with the reason |

`noTestNotices` has one more condition. For every test target in which the
change touched a file, the first run has to name an XCTest test of that
target. Phase 0 found three pull requests where everything passed without
the fix only because the tests that mattered were not compiled, and asked
that this never be read as a pass.

It shares its setup with `telltale mutants`: the project has to be the root
of its repository with nothing uncommitted, the same test arguments are
refused, and no command inherits the variables that move git or the build.

## What failed first

On the first run F2 failed. For #885 the tool named two tests as cut short:
`test_isEqual`, which Phase 0 has as crashing, and
`BitArrayTests.test_replaceSubrange_Array`, which passes.

Without the change a test crashes. SwiftPM then prints that the test
process ended on a signal, and that message landed in the middle of another
test's line:

```
Test Case '-[BitCollectionsTests.BitArrayTests test_reperror: Process '…/xctest …' exited with unexpected signal code 5
laceSubrange_Array]' passed (0.194 seconds).
```

The tool had the test's output and the build's messages in one file. The
test had started, its "passed" line was cut in two, and so it read as cut
short. The result, `testsNotice`, was right. The list of witnesses was not.

The tests' lines go to standard output, and the build's and SwiftPM's own
messages to standard error. Each now has a file of its own, here and in the
unchanged project's run of `telltale mutants`, and tests are read from the
first.

The expectation caught it because it named the tests that may be cut short.
An expectation of the result alone would have passed.

One more thing came up while this was mended. A unit test of step 4, for a
file kept with CRLF that an attribute says to convert, failed once and
passed four times. Git notices such a file only when it reads it again, and
whether it does depends on the clock. The tool now asks git outright
whether it would store the file as the commit does, and refuses if not.

## Time

| Case | Phase 0, three builds and a confirming run | Here, two builds |
|---|---|---|
| #888 | 95 s | 60 s |
| #885 | 122 s | 74 s |
| #825 | 78 s | 64 s |
| #827 | 93 s | 63 s |

## Limits

What Phase 0's harness did and this does not:

- **It does not go on after a crash.** The tests that the crash cut off do
  not run and are counted as not run. For #885 that is 67 of 129. Phase 0
  ran them again and found a second crashing test.
- **It does not run a witness again alone** to confirm it. A test that fails
  by chance is a witness here.
- **It tries one revert.** When the whole change does not build without
  itself, as for a new feature with tests, the answer is
  `doesNotBuildWithoutIt`. Phase 0 tried narrower reverts, one file at a
  time, and found a failing test that way for 3 of 16 such pull requests.
- **It does not build the base.** Phase 0 ran the merge base as a third
  control. Which tests the change added is therefore not known here.

And of its own:

- **A test target whose tests are all Swift Testing cannot be shown to have
  run**, because the console does not print a Swift Testing test's module.
  A change that touches such a target and makes no test fail ends
  `notDeterminable`.
- **What is a test file is decided by folder.** Everything under a test
  target's folder is kept, sources or not. A helper for tests that lives in
  a library target is undone with the rest.
- **How a test failed is two kinds**, failed and cut short. A timeout of
  the whole run is `notDeterminable`.
- The limits of step 3 that are about reading test runs stand: a Swift
  Testing test is its name, and flaky tests are not handled.

## Reproducing

```sh
swift build -j 4
python3 experiments/phase1-step5/accept.py run unit failing-with tests-not-run added-file tests-only
python3 experiments/phase1-step5/accept.py run 888 885 825 827
python3 experiments/phase1-step5/accept.py run mutants-fixture mutants-early
python3 experiments/phase1-step5/accept.py check
```

It needs step 2's clone of swift-collections under `.work/trial/`, and for
the last two cases the SwiftMutator binary. About eight minutes.
