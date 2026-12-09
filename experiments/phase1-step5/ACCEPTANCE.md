# Phase 1, step 5: fail-before in the tool

Written on 2026-12-09, before the code. If an expectation below turns out to
be wrong, the report says so. It is not changed here after the fact.

## What is to be built

`telltale fail-before --base <ref>`: the second check of the plan. It undoes
the change's non-test files, keeps its tests, builds from nothing and runs
the tests. A test that passes with the change and fails without it shows
that the tests notice the change. If every test still passes, nothing shows
it.

Phase 0 measured this on 60 pull requests with a throwaway harness
(`experiments/phase0/`). This step puts it in the tool, with the rules the
wrapper already follows: clones of its own, a build from an empty folder for
each, test runs read test by test from the console, and nothing reported
that was not seen.

## How it works

1. **With the change.** A clone at the commit, built and tested. If the
   tests do not pass, nothing is judged.
2. **Without it.** A second clone at the commit, in which every file the
   change touched is put back to what it was at the merge base, except:
   files of test targets, by `swift package describe`, and package manifests
   (`Package.swift`, `Package@swift-*.swift`, `Package.resolved`). A file the
   change added is removed. Then built from nothing and tested.
3. **The comparison**, test by test, by name:
   - *fails without the change*: passed in 1, and in 2 has a failed outcome;
   - *cut short without the change*: passed in 1, and in 2 started and has no
     outcome, as when the process dies in it;
   - *not run without the change*: passed in 1 and is not named in 2 at all.
     After a crash the rest of that process's tests are not run. These are
     not witnesses of anything.

The result is one of:

| Result | When |
|---|---|
| `testsNotice` | At least one test fails or is cut short without the change |
| `noTestNotices` | Run 2 is whole: every test of run 1, by name, with the outcome it had |
| `doesNotBuildWithoutIt` | Run 2 did not build. The compiler's first errors are given |
| `notDeterminable` | Anything else, with the reason |

`noTestNotices` has one more condition, from Phase 0's requirement that a
change to tests which did not run is never a pass: for every test target in
which the change touched a file, run 1 has to name at least one XCTest test
of that target's module. Swift Testing's console lines do not name the
module, so a target whose tests are all Swift Testing cannot meet it, and
the result is `notDeterminable`.

How a test failed, by an assertion or by a crash, is reported as the two
kinds above and no finer.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed.

All four pull requests are in apple/swift-collections, with the three
package traits and the test filter Phase 0 used. Phase 0's record of each is
in `experiments/phase0/results.jsonl`.

**F1. #888** (base `187c38b16`, head `172e2d0ef`, `ContainersTests`).
Phase 0: category A, two tests fail on an assertion. Expected:
`testsNotice`, and the tests that fail without the change are exactly
`-[ContainersTests.Container_SpanwiseZip_Tests test_earlyExitWithinSpan]`
and `-[ContainersTests.Container_SpanwiseZip_Tests test_spanLayouts]`. None
cut short, none not run.

**F2. #885** (base `aaba16c8c`, head `02363b16b`, `BitCollectionsTests`).
Phase 0: category A2, tests fail only by crashing; it ran each again alone
and confirmed two. Expected: `testsNotice`; no test with a failed outcome;
at least one test cut short, and every test cut short is one of
`test_isEqual` and `test_isStrictSubset` of
`BitCollectionsTests.BitSetCountedTests`; some tests not run.

**F3. #825** (base `24b919a5b`, head `13045ef84`, `HeapTests`). Phase 0:
category B, everything passes without the fix. Expected: `noTestNotices`.

**F4. #827** (base `ed857ee87`, head `5bfbff491`, `BasicContainersTests`).
Phase 0: category C, the test target does not build without the change.
Expected: `doesNotBuildWithoutIt`, with an error in
`Tests/BasicContainersTests/RigidDictionaryTests.swift`.

**F5. A package made for the cases the four do not show**, each a run of
the tool:

- the tests fail with the change: nothing judged, exit status 1;
- the change touches a test target none of whose tests ran (a filter that
  leaves it out), and every test that ran passes without the change:
  `notDeterminable`, not `noTestNotices`;
- the change adds a source file and a test that uses it: without the
  change the added file is gone and the build fails:
  `doesNotBuildWithoutIt`;
- the change touches only test files: there is nothing to undo, and the
  result is `notDeterminable` with that reason.

**F6. What is undone is what is said.** In F1 to F4 the report lists the
files put back and the files kept, and in the second clone
`git diff --name-only <commit>` is exactly the list of files put back.

**F7. Nothing private in the output**, in the sense step 3's report gives:
none of this machine's folders or names in the six outputs.

**F8. Steps 3 and 4 still hold**: the wrapper's unit tests pass, and
`telltale mutants` gives the recorded verdicts on step 2's fixture and the
early-return package.

## What decides

All pass: both checks of the plan are in the tool, and Phase 2, the
receipt, starts.

F1 to F4 differ from Phase 0 in the result: stop. One of the two is wrong
about a pull request, and that has to be settled by hand first.

Anything else fails: fix and run again, and say in the report what failed
first.

## Not covered

What Phase 0 did and this does not: running each witness again alone to
confirm it, going on after a crash to run the tests the crash cut off,
trying narrower reverts when the whole one does not build, and a run of the
base as a third control. Each is a limit of this step and is said in its
report.
