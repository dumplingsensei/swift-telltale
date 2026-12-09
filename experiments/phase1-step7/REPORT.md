# Phase 1, step 7: fail-before after a second review

Run on 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64, four build
jobs. What this step had to show was fixed in `ACCEPTANCE.md` before the
code was written.

## Result

**Eight of eleven expectations pass. Y4, Y10 and Y11 fail as written**,
and in each it is the expectation that was wrong. None is changed in
`ACCEPTANCE.md`. The tool these results are of is the one after a review
of this step, which took two things out of it again: see "What the review
of this step found".

- **Y4 expected a report to be read that is not there, or cannot be
  read.** It expected a Swift Testing failure whose message holds an
  escape character to be a witness. With the default build system `swift
  test` leaves no report of Swift Testing's tests at all in that case: it
  says "invalid character in attribute value" and the file is not there. A
  run of `swift test` by hand, with and without `--parallel`, gave the
  same. With `--build-system native`, a reviewer's run showed, the file is
  left with the byte in it, and is then not XML. Either way the result is
  `notDeterminable`.

  *Put right after the step was merged.* It is not the build system
  alone. A package of one test target was run with each: the file is left
  under both, with the byte in it, and is not XML. With two test targets
  the default build system leaves no file, and says "invalid character in
  attribute value", and the other leaves one that is not XML. So `swift
  test` gives up where it has more than one report of Swift Testing's to
  put together. The cause is known upstream: swiftlang/swift-testing
  issue 1917, open, on control characters in that report.
- **Y11 named two unit tests that now hold the opposite.** "A witness
  among entries of one name of which one did not pass" and "a report with
  a control character, read" were two things this step built. Both were
  taken out after the review of this step. The tests are there and pass,
  and say that there is no such witness and that such a report is not
  read.
- **Y10 expected a byte-for-byte match that a made package cannot give.**
  W4 of Phase 2's step 2 holds six receipts against those made before its
  change. One of the six is of a package that each runner makes anew, so
  it is of another commit here. But for the commit and the merge base,
  that receipt is the one before, in both files. W1, W2, W3 and W5 pass,
  and the outputs for #885, #888 and #825 are the same bytes as step 6's.

| Expectation | Result | Evidence |
|---|---|---|
| Y1. The four pull requests | pass | #888 `testsNotice`, 2 of 58 fail; #885 `testsNotice`, 2 of 129; #825 `noTestNotices`, 36; #827 `doesNotBuildWithoutIt`. The witnesses are step 6's and Phase 0's |
| Y2. A test that ends differently without the change | pass | A test that skips itself without the change, the same with a printed line that it was skipped, and a process that ends with status 0 before the assertion: each `notDeterminable`, naming the test. In each both report files have the test as passed, and XCTest says that it passed in the run with the change only. Step 6's printed lines with a change no test notices: still `noTestNotices` |
| Y3. A declaration over two lines | pass | `notDeterminable`: "its test testSplit did not pass with the change" |
| Y4. An escape character in a failure's message | **fail** | `notDeterminable`, not `testsNotice`. No report of Swift Testing's tests is left. See above |
| Y5. Arguments refused | pass | `-vl`, `-ql`, `--disable-xctest`, `@flags.args`: exit status 2, nothing built |
| Y6. The receipt and counts that do not fit | pass | The four are refused with exit status 2 and nothing written. Each of this step's 22 outputs makes a receipt |
| Y7. Step 6's other made cases | pass | X5b, X5d, X6, X7, X8 and X9 as step 6 had them |
| Y8. Undone as said, nothing private | pass | 19 of 22 cases undid something, each exactly the files it lists. 22 outputs hold none of this machine's folders or names |
| Y9. The other check | pass | `telltale mutants` gives what step 4 recorded for both packages |
| Y10. The receipt's checks | **fail** | W4 fails for the receipt of a made package. See above |
| Y11. The unit tests | **fail** | 135 tests in 17 suites pass, and the six tests it names are among them. Two of the six hold the opposite of what it names. See above |

`acceptance.json` holds the evidence and `outputs/` the tool's JSON for the
22 fail-before cases.

## What was built

**The console of both runs is compared.** SwiftPM writes an entry for
each XCTest test that says whether the test's process ended well. A test
that skips itself, and a test whose process ends with status 0 before the
test does, are in that file as the tests that passed are. So two runs
could read alike in their files where a test no longer ran its assertion,
and step 6 gave `noTestNotices`.

XCTest itself says on the console that a test passed and that a test was
skipped. Both runs' consoles are now read for those two lines. For every
XCTest test the two files have as passed, the two consoles have to have
the same of them: that it passed, that it was skipped, both, or neither.
Else the result is `notDeterminable`, with the first such test named.

What the console can do is still only to take away:

- a test out of those that passed with the change. As before, one that
  XCTest says was skipped. And now one that XCTest does not say passed:
  a process that ends with status 0 before its test does, in the run with
  the change, is no witness when the test fails without it;
- `noTestNotices`, which becomes `notDeterminable`.

No line on it makes a witness, unmakes a failure, or gives `noTestNotices`
where the report files would not.

This gives back one of the two things step 6 gave less than step 5: a
test that passes with the change and skips itself without it is
`notDeterminable` again. The first review's finding, a printed line that
cancels a true skip, does not come back with it, because the two lines are
compared as a pair. A test that prints "skipped" of a test that passed has
both lines in that run, and the run where it truly skipped has one.

**The rest**, by the review's findings, is under the next heading.

## What the review found

One review, by a second model, of step 6's rework. It confirmed that the
nine findings of the first review were dealt with as step 6's report says,
and made nine of its own. Each was held against the code.

1. **A process that ends with status 0 before its assertion counts as a
   pass**, and the result was `noTestNotices`. Right. Dealt with as above
   (Y2c).
2. **A report that could not be removed before a run was read as that
   run's.** Right. Nothing is read now if something is still at a
   report's path after it was cleared: `notDeterminable`.
3. **`func` and a test's name on two lines were not seen** by the scan of
   a touched test file, so a test that a filter left out did not stop
   `noTestNotices`. Right, and older than step 6. The scan now goes over
   line ends (Y3).
4. **Counting by name.** Four things.
   - A name with one entry that passed and one that did not, both failed
     without the change, was no witness, though the one that passed must
     have failed. This step first made such a name a witness. The review
     of this step showed that wrong, and it is no witness again: see
     below.
   - Such a name gone from the reports was not counted among the tests in
     no report. It is now. Where which entry is gone cannot be told, the
     count is the most it can be.
   - A witness is counted as one name where the tests that passed are
     counted by entry. Not changed: said in the output's description and
     under "Limits".
   - A name of XCTest's and one of Swift Testing's could be the same in a
     made-up pair of files. Not taken up: XCTest's names start with `-[`
     and Swift Testing's with a module's name, and no file a toolchain
     writes has the two alike.
5. **A failure's message with an escape character made the report
   unreadable**, and the reason given spoke of a process that died. This
   step first read a control character as a space. The review of this
   step showed that unsafe, and such a report is not read again: see
   below. What stays: the reason says that the file holds a control
   character, and the reason for a missing report names `swift test` not
   being able to read it beside a process that died.
6. **The receipt still took counts that do not fit.** Right. It refuses
   the four of Y6 now.
7. **The argument filter.** `-vl` and `-ql` list the tests and run none,
   and got through: refused now. So is `--disable-xctest`, by fail-before
   alone, which `swift test` does not take beside the way the tests are
   run here. An option's
   value that starts with `@` is still refused when it is an argument of
   its own, since `swift test` would read a file of that name if there
   were one. The message now says to write `--option=@value`.
8. **A test argument that holds an absolute path is in the output as
   given.** Not taken up as a fault: it is the user's own text, and this
   machine's folders and name are taken out of it. It is under "Limits".
9. **Four shapes of a report file were read that should not be.** Right.
   Failures and errors are each held to their own elements, a test has one
   `skipped` at most, each library's count of tests is held to what that
   library counts, and the encoding is looked for in the whole of the
   file's declaration.

It also found three checks of step 6 that could pass, or fail, for a
reason other than the one they name. This step's runner has them stricter:

- X5d now also needs XCTest's own line that the test passed, in the run
  with the change, beside the printed one. So the test did not skip
  itself.
- X6b takes a reason that says the report was not written or that it
  cannot be read. Both happen when the process dies.
- Phase 2's R9 and R1, in step 2 of Phase 2's runner (see its report).

## What the review of this step found

A second review, of this step as it first stood and of step 2 of Phase 2
with it. Eleven findings, each held against the code. The runs above are
of the tool after them.

Two are of things this step had added, and both are taken out again:

1. **The witness among entries of one name.** With one entry that passed
   and one that did not, two failures without the change were taken to
   show that the one that passed fails. That holds only if the two runs
   have the same tests, and as many entries of a name do not show that:
   the review declared tests in the code under test, which is undone, and
   got `testsNotice` for tests that never passed. The rule is step 6's
   again: every entry of the name passed with the change.
2. **A control character read as a space.** In `<failure` and `message`
   with such a byte between them, the space makes an element with an
   attribute of what was not XML. Between `encoding` and `=` it hid from
   the check an encoding that the parser then used. A report with a
   control character is not read.

The others:

3. **What a test writes before XCTest's line, with no line end, hid the
   line**, since the name was read from the first quotation mark. A test
   that skipped itself with the change then counted as passed, and its
   failure without the change was a witness. A name is now read without
   quotation marks or brackets in it. And an XCTest test passed with the
   change only if XCTest said so: the review also had a process that ends
   early with the change, and fails without it, as a witness.
4. **Lines printed in both runs, each the other run's, still give
   `noTestNotices`** for a test that passes with the change and skips
   itself without it. Right, and not closed. This report said that the
   true line had to be kept off the console for that. It does not: see
   "Limits".
5. **A test that wrote the start of a colour code before XCTest's line**
   lost that line to the taking out of colour codes, and an honest project
   got `notDeterminable`. XCTest's lines are now looked for in the console
   as it is.
6. **A test name in backticks was not found** by the scan of a touched
   file. It is now.
7. **A count too large to add to stopped `telltale receipt`** with no
   message. The check no longer adds.
8. **The count of tests in no report can be more than are gone**, where a
   name has entries that passed and entries that did not. Not changed: it
   is the most it can be, and the output's description says so.
9. **`Build complete!` on standard output, with no report, was taken for
   a build that failed.** Both streams are looked at now.
10. **Arguments.** `--disable-xctest` was refused for the mutation check
    too, which does not run the tests that way: fail-before alone refuses
    it now. A flag behind `-Xlinker` and its like was taken for one of
    `swift test`'s. `--show-codecov-path`, which runs no test, got
    through, and so did `-vls`.
11. **The rule for "pass" in step 2 of Phase 2** missed two starts of a
    sentence. That is in that step's report.

And of the account of Y4 it found that the report said too much: with
`--build-system native` the file is left. That is put right above.

Not done: the review would have the check of the console come after the
check of touched test files, so that the plainer reason is given first.
And three checks of this step's runner show less than they could: that
both test commands ended with status 0 is taken from the reason given,
and the tests Y11 names are looked for in the sources.

## After the step was merged

The owner asked for a review of the rework above. It was cut short by
the reviewing service before it gave any findings. What it had made in
its work folder was read, and showed four things. The runs in this report
were made again after them, with one case more.

- **Tests declared in the code under test.** Both reviews before had
  come to this from different sides, and the cut-short one was at it
  again. Such a test is undone with the code, so without the change it
  can be another test by the same name. A first answer went by the module
  a test's name starts with, and the review below showed that wrong. See
  there for what is done now.
- **The receipt took errors of a build beside a result that is not of a
  build that failed**, and a result of a run without the change with
  nothing undone for it. Both are refused.
- **A count of lines too large to add to stopped `telltale receipt`**
  with no message, in the mutation check's output this time. Counts are
  held to what a file can hold before anything is added.
- **`-Xswiftc -Xfrontend --show-codecov-path` got through.** The
  argument behind a flag for another tool was let through whenever the
  argument before it read like such an option, and here that was itself
  the flag for the other tool. One argument is let through now, behind
  the options of `swift test` that take such a flag and no other. Other
  spellings that turn XCTest off are refused as `--disable-xctest` is.

What that review would have said beyond this is not known.

Then a full review was made, of ordinary packages only: test code and
layouts that real packages have, and no test written to mislead. Eight
findings.

1. **A test method inherited from a class in a support library was a
   witness**, though the change had rewritten the method. Its name has the
   module of the class that inherits it, which is a test target's, so the
   rule by module let it through. And (its finding 5) the same rule left
   out a test in a library file the change had not touched, which is the
   same test in both runs. The rule by module is gone. Now the files a
   change undoes are looked at: if one of them holds test code (it
   imports XCTest or Testing, or names a test case class, a test or a
   suite), the change is not judged, and no second build is made. The
   added case gives `notDeterminable` that way.
2. **A test that XCTest never ran read as one that passed**, twice over,
   and the two runs agreed. SwiftPM asks XCTest for each test by name. For
   a test case class nested in a type, XCTest finds no test of that name
   and ends with status 0, and the report has the test as passed. Since
   this step such a test is not among those that passed, but with another
   test beside it the result was `noTestNotices`. Now an XCTest test the
   report has as passed, and of which XCTest says neither that it passed
   nor that it was skipped, stops `noTestNotices`.
3. **The scan of a touched test file missed three declarations**: a block
   comment between `func` and the name, a name with a character that is
   no letter, and a method named for XCTest with `@objc(test…)`. All three
   are found now. The scan is still of the text.
4. **A test case class renamed with `@objc(...)`** is on the console by
   that name and in the report by its Swift name. Its tests are then not
   said to have passed, are no witnesses, and stop `noTestNotices`. Not
   changed: under "Limits".
5. See 1.
6. **`-Xswiftc -v` was taken for a verbosity of `swift test`**, which was
   then not asked to name each test. A flag for another tool is no longer
   looked at for that. `--show-code-coverage-path`, another name for an
   option already refused, is refused. `-Xlinker @loader_path/…` is still
   refused as a file of arguments, and the message names the form that is
   taken, `-Xlinker=@loader_path/…`.
7. **A Swift Testing test with fewer arguments without the change reads
   the same.** Known, and under "Limits".
8. **The receipt refuses a count of over a thousand million.** Left.

It also found that this report's limits still said both checks refuse
`--disable-xctest` (put right), and that three checks of the runner show
less than they could, as the review before had.

## Limits

- **A test that sets out to deceive still can.** To what step 6's report
  lists: a test that passes with the change and skips itself without it,
  where something prints in each run XCTest's line of the other. Both
  consoles then have both lines. The files alone would give
  `noTestNotices` for it too.
- **A change that undoes a file with test code in it is not judged.**
  That is told from the file's text, so a file that only names XCTest in
  a comment is taken for one.
- **A test case class nested in a type is not run** by `swift test
  --parallel`, and one renamed with `@objc(...)` is on the console by
  another name than in the report. A package with either gets
  `notDeterminable` where it would have got `noTestNotices`, and such a
  test is no witness.
- **Which tests a touched test file defines is still read from its
  text.** Three reviews each found a declaration the scan missed. Asking
  `swift test list` for the tests of the touched target, and holding all
  of them to have passed, would not need the text.
- **XCTest's lines are relied on for the run with the change.** A test of
  which the console does not have XCTest's line that it passed is not
  among those that passed, so it is no witness. On the four pull requests
  every entry has its line.
- **A failing Swift Testing test whose message holds a control character
  is never a witness.** The report is then not XML, or, with the default
  build system and more than one test target, is not left at all. This is
  Swift Testing's doing and is known there (swiftlang/swift-testing issue
  1917).
- **A count of witnesses is a count of names.** Where two entries share a
  name, one name can stand for two tests. And the count of tests in no
  report is the most it can be where a name has entries of both kinds.
- **A Swift Testing test with arguments is one entry**, as before.
- **A test argument is given back as the user gave it**, but for this
  machine's folders and name.
- **The scan of a touched test file is of its text.** A comment between
  `func` and the name hides a test from it. A test in a block comment is
  found, and then has to have run.
- **`--disable-xctest` is refused by fail-before**, which runs the tests
  in a way `swift test` has for XCTest only.
- **The mutation check still reads the console.**

## Reproducing

```sh
swift build -j 4
python3 experiments/phase1-step7/accept.py run unit printed-quiet printed-noticed printed-skip crash-xctest \
    crash-swift-testing same-name skips-itself skips-without skips-without-printed exits-early \
    split-declaration escape-in-message tests-in-library failing-with tests-not-run added-file tests-only \
    one-left-out
python3 experiments/phase1-step7/accept.py run 888 885 825 827
python3 experiments/phase1-step7/accept.py run mutants-fixture mutants-early
python3 experiments/phase1-step7/accept.py check
```

About fifteen minutes in all. It needs the clone of swift-collections under
`.work/trial/` and the SwiftMutator binary, as step 5 did. `check` ends
with status 1, for Y4, Y10 and Y11.
