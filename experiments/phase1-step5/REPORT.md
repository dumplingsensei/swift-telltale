# Phase 1, step 5: fail-before in the tool

Run on 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64, four build
jobs. What this step had to show was fixed in `ACCEPTANCE.md` before the
code was written.

## Result

**F1 to F8 pass, F4 against a wider reading than was written**, with the
tool as it stands after a review. Four things have to be said with that:

- On the first run F2 failed. See "What failed first".
- **The version that then passed everything could remove a file outside its
  work folder.** A review showed it. How a change is undone was rewritten.
  See "What the review found".
- **F4 named a file it should not have.** It expects the compiler's error
  in `RigidDictionaryTests.swift`, as Phase 0 recorded. The build stops at
  the first test file that fails to compile, and which one that is differs
  from run to run: the first run of this step had that file, a later one
  `UniqueDictionaryTests.swift`, both of the same test target. The result,
  `doesNotBuildWithoutIt`, was the same each time. The check is now for an
  error in a test file of that target.
- **Two conditions are stricter than `ACCEPTANCE.md` wrote them.** That a
  change to tests which did not run is never a pass was written as "some
  XCTest test of the target ran". It is now "every test that a touched test
  file defines passed". And `testsNotice` now also needs a test command
  that failed. Both follow from the review, and neither changes the result
  of an acceptance case.

| Expectation | Result | Evidence |
|---|---|---|
| F1. swift-collections #888 | pass | `testsNotice`. Without the change exactly the two tests Phase 0 recorded fail, of 58 |
| F2. swift-collections #885 | pass | `testsNotice`. Without the change one test is cut short, one of the two Phase 0 confirmed, and 67 of 129 do not run |
| F3. swift-collections #825 | pass | `noTestNotices`. Without the change all 36 tests run and pass |
| F4. swift-collections #827 | pass, read wider | `doesNotBuildWithoutIt`, with the compiler's errors in a test file of the target Phase 0 named. Not always the file it named |
| F5. A package made for it | pass | Four runs: three end `notDeterminable` with the reason, one `doesNotBuildWithoutIt` |
| Added after review | pass | A filter that leaves out one test of a touched test file: `notDeterminable`, naming the test |
| F6. What is undone is what is said | pass | In every case that undoes anything, what was built differs from the commit in exactly the files the report lists, and holds each as the merge base does |
| F7. Nothing private in the output | pass | Eight outputs hold none of this machine's folders or names |
| F8. Steps 3 and 4 still hold | pass | 104 unit tests; `telltale mutants` gives what step 4 recorded for both packages, mutant by mutant |

`acceptance.json` holds the evidence and `outputs/` the tool's JSON for the
nine fail-before cases.

The four pull requests are one of each kind Phase 0 found, in one package.
That is what this covers.

## What was built

`telltale fail-before --base <ref> [-- <swift test arguments>]`.

1. **With the change.** A clone at the commit, built from nothing and
   tested. If its tests do not pass, nothing is judged.
2. **Without it.** A commit is made whose tree is the commit's, but for the
   files the change touched, which are as the merge base has them. A file
   the change added is not in it. Left as they are: files of a test target,
   by `swift package describe`, and the package manifests. The commit is
   made from git's objects, checked against the merge base path by path,
   and then checked out by git into a clone that has nothing checked out.
   Built from nothing and tested.
3. **The comparison**, test by test, by name. A test that passed with the
   change and has a failed outcome without it *fails without the change*.
   One whose name started without it and has no outcome at all is *cut
   short*. One that is not named at all *did not run*, and shows nothing.

| Result | When |
|---|---|
| `testsNotice` | At least one test fails or is cut short without the change, and the test command failed |
| `noTestNotices` | Without the change the run is whole: every test of the first run, by name, with the outcome it had, and the test command ended with status 0 |
| `doesNotBuildWithoutIt` | Without the change no test started, the build did not say it completed, and the log holds a compiler's error. The first five are given |
| `notDeterminable` | Anything else, with the reason |

`noTestNotices` has more conditions, because it is the result that reads
like good news:

- Some test passed with the change.
- No two tests of one name had different outcomes with the change. The
  console prints a Swift Testing test without its suite, so one could have
  taken the other's outcome and the log would read the same.
- Every test that a touched test file defines passed with the change, by a
  reading of the file's text for `func test…(`. A file that defines none,
  such as a fixture, needs some XCTest test of its target to have passed. A
  touched file with Swift Testing tests ends `notDeterminable`: the console
  does not say which of them ran.

Phase 0 found three pull requests where everything passed without the fix
only because the tests that mattered were not compiled, and asked that this
never be read as a pass.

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

## What the review found

A review by Codex (GPT 6.2 Sol, high effort, in a checkout of its own) of
the version that passed everything.

1. **A file outside the clone was removed.** The base had a link, `Fixture`,
   to a folder beside the repository. The change made `Fixture` a folder
   with a file in it. The tool put the link back and then removed the file
   the change had added, through the link. The reviewer ran it, and the
   file beside the repository was gone. The tool no longer puts anything
   back by hand: see "What was built", step 2. A unit test holds the case.
2. **The second build could land outside the work folder**, where the base
   has `.build` as a link and the change removes it. A commit without the
   change that tracks `.build` is now refused.
3. **A test that passed was named as cut short**, because it printed a line
   that reads like the runner's start of a test. Two changes: a name is cut
   short only if it has no outcome at all, and no witness is taken from a
   test command that ended with status 0.
4. **Another test stood in for the changed one.** With a filter that ran one
   test of a touched file and left out the changed one, the result was
   `noTestNotices`. So did a run in which every test was skipped. The
   condition is now per test, as above, and the first case is in the
   acceptance runs.
5. **Two Swift Testing tests of one name swapped outcomes** and the logs
   read the same. Such a pair now ends `notDeterminable`.
6. **Undoing `.gitattributes` left files as the other commit's settings had
   written them.** Checking the commit out into an empty folder writes each
   file as its own commit says. A unit test holds the case.
7. **"Does not build" was said of a run that built**, where a test class's
   set-up failed with a message that reads like a compiler's. And it was
   not said of a C file that failed to compile. The tool now goes by
   whether the build said it completed, and reads errors in files of any
   kind.
8. **A submodule the change moved was not seen.** Such a change now ends
   `notDeterminable`.
9. **A path outside the project in a compiler's error** was copied into the
   report. Such a file is now given by its name alone.

And three that refused runs that could have worked: a test target whose
module name differs from its name, a test target at the package's root, and
a file the change turned into a folder. All three are mended.

Not acted on: SwiftPM's own caches for dependencies and manifests are
outside the work folder, as they are for any `swift build`.

## Time

| Case | Phase 0, three builds and a confirming run | Here, two builds |
|---|---|---|
| #888 | 95 s | 62 s |
| #885 | 122 s | 78 s |
| #825 | 78 s | 66 s |
| #827 | 93 s | 65 s |

## Limits

What Phase 0's harness did and this does not:

- **It does not go on after a crash.** The tests of that process that the
  crash cut off do not run and are counted as not run. Other test processes
  still run. For #885 that is 67 of 129. Phase 0 ran them again and found a
  second crashing test.
- **It does not run a witness again alone** to confirm it. A test that fails
  by chance is a witness here.
- **It tries one revert.** When the whole change does not build without
  itself, as for a new feature with tests, the answer is
  `doesNotBuildWithoutIt`. Phase 0 tried narrower reverts, one file at a
  time, and found a failing test that way for 3 of 16 such pull requests.
- **It does not build the base.** Phase 0 ran the merge base as a third
  control. Which tests the change added is therefore not known here.

And of its own:

- **A change that touches Swift Testing tests is never `noTestNotices`**,
  because the console does not say which Swift Testing tests ran.
- **Which tests a file defines is read from its text**: `func test…(` on a
  line that is not a comment. A test in a block comment is counted, and
  then has to have run.
- **What is a test file is decided by target.** A file belongs to the
  innermost target whose folder it is in. A helper for tests that lives in
  a library target is undone with the rest.
- **A test can still print what reads like the runner's line.** A failed
  outcome printed by a test, in a run whose command failed for another
  reason, would be taken for a witness.
- **What is built without the change is a commit of the tool's making**, on
  top of the commit under test. A build that reads git's state sees that.
- **How a test failed is two kinds**, failed and cut short. A timeout of
  the whole run is `notDeterminable`.
- The limits of step 3 that are about reading test runs stand: a Swift
  Testing test is its name, and flaky tests are not handled.

## Reproducing

```sh
swift build -j 4
python3 experiments/phase1-step5/accept.py run unit failing-with tests-not-run added-file tests-only one-left-out
python3 experiments/phase1-step5/accept.py run 888 885 825 827
python3 experiments/phase1-step5/accept.py run mutants-fixture mutants-early
python3 experiments/phase1-step5/accept.py check
```

It needs step 2's clone of swift-collections under `.work/trial/`, and for
the last two cases the SwiftMutator binary. About eight minutes.
