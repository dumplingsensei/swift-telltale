# Phase 1, step 7: fail-before after a second review

Written on 2026-12-09, before the code. If an expectation below turns out
to be wrong, the report says so. It is not changed here after the fact.

## Why

Step 6 was reworked after a review, and the owner asked for a review of
the rework (decision 16 in `PLAN.md`). It made nine findings. Each was
held against the code. Eight are right in what they say the tool does, and
this step is what is done about them. They are listed under "What the
review found" in this step's report, with the one that is not taken up.

## What the review saw, and this step rests on

These were runs of the reviewer on Swift 6.4.2, not runs made here. The
expectations below that rest on them are marked, and if one of them is not
as the review saw it, that expectation shows it.

1. An XCTest test whose process ends with `exit(0)` before the test does
   is in SwiftPM's report as the tests that passed. The console has
   XCTest's line that the test started, and no line that it passed.
2. A message of a Swift Testing issue that holds an escape character is
   written into the report as that byte, which XML does not allow. The
   file is then not well-formed.
3. `-vl` and `-ql` as test arguments put `swift test` into listing tests.
   `--disable-xctest` beside `--num-workers` is an error of `swift test`.
4. `func` and a test's name on two lines is one declaration to the
   compiler.

And one thing from this repository's own recorded runs, looked at before
this was written: with `--parallel --verbose`, the console of each run of
step 6's four pull requests has XCTest's line that a test passed once for
each entry its report file has as passed (36 and 36, 129 and 127, 58 and
56).

## What is to be built

**The console, for one more thing.** Step 6 compares two runs by their
report files alone, and reads the console of the run with the change for
XCTest's line that a test was skipped. So a test that passes with the
change and skips itself without it, or whose process ends early without
it, reads the same in both files, and the result was `noTestNotices`.

Now the console of both runs is read for two of XCTest's own lines about
each XCTest test: that it passed, and that it was skipped. `noTestNotices`
is given only if, for every XCTest test the two files have as passed, the
console of the two runs has the same of those two lines. Else the result
is `notDeterminable`.

What the console can do is still only to take away. It can take a test out
of those that passed with the change, as before. And it can turn
`noTestNotices` into `notDeterminable`. It cannot make a test fail, cannot
make a failed test pass, and no line in it leads to `testsNotice` or to
`noTestNotices` where the report files alone would not.

**The rest**, by the review's findings:

- A file at a report's path that cannot be removed before a run:
  `notDeterminable`, and no report is read.
- The test functions of a touched test file are found over line ends, so
  that `func` and the name may be on two lines.
- Entries of one name are counted more closely. A name is a witness if it
  has as many entries without the change as with it, and more of them
  failed without it than did not pass with it: then some entry that passed
  fails, whichever it is. A name of which some entry passed and not all
  are reported without the change is counted among those in no report.
- Control characters in a report file are read as spaces. They cannot be
  part of the file's structure. A report that cannot be read is said to be
  that, and not to be missing.
- The receipt refuses more outputs whose counts do not fit: witnesses and
  tests in no report that are more than the tests that passed, a name
  twice or an empty one among the witnesses, and a build that failed with
  tests still counted as reported.
- Refused as test arguments, beside those of step 6: a run of the short
  flags `q`, `v` and `l` with `q` or `l` in it, and `--disable-xctest`.
  The message for `@file` says how to give an option a value that starts
  with `@`.
- A report file is read more strictly: failures and errors are counted
  each against its own elements, a test has one `skipped` element at
  most, XCTest's file has as many entries as it says tests and Swift
  Testing's as many as its tests and its skipped, and the encoding is
  looked for in the whole of the file's declaration.

The output's schema stays `telltale.failBefore/1`: no field changes.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed.

**Y1. The four pull requests give what they gave.** X1 to X4 of step 6,
with the same witnesses and counts.

**Y2. A test that ends differently without the change, where the files
read alike.** On the made package of step 6:

- *a.* A test passes with the change and skips itself without it (step
  6's case, which gave `noTestNotices`): `notDeterminable`. The reason
  says that the console differs, and names the test.
- *b.* The same, and a test prints in both runs XCTest's line that this
  test was skipped: `notDeterminable`. This is the case of the first
  review's first finding.
- *c.* Without the change the code under test ends the process with
  status 0 before the test's assertion: `notDeterminable`, naming the
  test. (Rests on 1 above.)
- *d.* In each of the three, both report files have that test as the
  tests that passed, and the test command ended with status 0 in both
  runs. Else the case shows nothing.
- *e.* Step 6's case of printed lines and a change no test notices is
  still `noTestNotices`: what a test prints in both runs alike takes
  nothing away.

**Y3. A declaration over two lines.** The change touches a test file that
declares a test with `func` and its name on two lines, and a filter leaves
that test out: `notDeterminable`, and the reason names the test. (Rests on
4.)

**Y4. An escape character in a failure's message.** Without the change a
Swift Testing test fails with a message that holds an escape character:
`testsNotice`, with exactly that test. The report file of that run holds
the byte. (Rests on 2.)

**Y5. Arguments refused.** `-vl`, `-ql`, `--disable-xctest` and
`@flags.args`: each refused with exit status 2 and no work folder made.
The message for `@flags.args` names the form `--option=@value`.

**Y6. The receipt and counts that do not fit.** `telltale receipt`
refuses, with exit status 2 and nothing written, an output of fail-before
that is otherwise one of this step's and has: (a) `notDeterminable` with
one test passed, two witnesses and one in no report; (b)
`doesNotBuildWithoutIt` with two tests passed and none in no report; (c)
`testsNotice` with one witness named twice; (d) `testsNotice` with a
witness whose name is empty. It makes a receipt of every output of this
step.

**Y7. Step 6's other made cases give what they gave**: X5b, X5d, X6, X7,
X8 and X9. For X6b the reason may say that the report was not written or
that it cannot be read, since both happen.

**Y8. What is undone is what is said**, in every case that undoes
anything. **Nothing private in the outputs.** As X10 and X11.

**Y9. The other check still holds.** `telltale mutants` gives what step 4
recorded for its two packages.

**Y10. The receipt's checks still pass.** Step 2 of Phase 2's runner, with
this step's outputs of fail-before in place of step 6's: W1 to W5 pass.

**Y11. The unit tests pass**, and among them are tests of: a witness among
entries of one name of which one did not pass; the count of tests in no
report for such a name; a report's path that cannot be cleared; the four
shapes of a report file the review found accepted, each refused; a report
with a control character, read; a test declared over two lines, found.

## What decides

All pass: the review's findings are dealt with as far as this step set
out to.

Y1 differs in a result: stop. That has to be settled by hand first.

Anything else fails: fix and run again, and say in the report what failed
first.

## Known beforehand, and not covered

- **A test that sets out to deceive still can**, as step 6's report says.
  New here: a test that skips itself without the change and prints
  XCTest's line that it passed, or one that prints in the run with the
  change the lines of the run without it. The files alone would give
  `noTestNotices` for these too.
- **The console's lines are only compared, not relied on.** If neither
  run has XCTest's line for a test, the two agree.
- **A Swift Testing test with arguments is still one entry**, and so is
  what the review found for names: two functions of one name are told
  apart by count only.
- **A count of witnesses is a count of names**, and the tests that passed
  are counted by entry. Where two entries share a name, one name can
  stand for two tests.
- **A test argument is given back as the user gave it**, but for this
  machine's folders and name. An argument that holds another absolute
  path is in the output as given. The review counted this as a fault. It
  is the user's own text, and it is left.
- **The scan of a touched test file is of its text**, not of its syntax.
  A comment between `func` and the name hides the test from it.
- **The mutation check still reads the console.**
