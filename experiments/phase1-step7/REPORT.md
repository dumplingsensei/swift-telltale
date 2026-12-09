# Phase 1, step 7: fail-before after a second review

Run on 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64, four build
jobs. What this step had to show was fixed in `ACCEPTANCE.md` before the
code was written.

## Result

**Nine of eleven expectations pass. Y4 and Y10 fail as written**, and in
both it is the expectation that was wrong. Neither is changed in
`ACCEPTANCE.md`.

- **Y4 rested on something the review saw and these runs did not.** It
  expected a Swift Testing failure whose message holds an escape character
  to be read from the report, as a witness. On this machine `swift test`
  leaves no report of Swift Testing's tests at all in that case: it says
  "invalid character in attribute value" and the file is not there. So
  the result is `notDeterminable`, with 4 tests in no report. A run of
  `swift test` by hand, with and without `--parallel`, gave the same. The
  tool cannot read a file that is not written.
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
| Y6. The receipt and counts that do not fit | pass | The four are refused with exit status 2 and nothing written. Each of this step's 21 outputs makes a receipt |
| Y7. Step 6's other made cases | pass | X5b, X5d, X6, X7, X8 and X9 as step 6 had them |
| Y8. Undone as said, nothing private | pass | 19 of 21 cases undid something, each exactly the files it lists. 21 outputs hold none of this machine's folders or names |
| Y9. The other check | pass | `telltale mutants` gives what step 4 recorded for both packages |
| Y10. The receipt's checks | **fail** | W4 fails for the receipt of a made package. See above |
| Y11. The unit tests | pass | 133 tests in 17 suites |

`acceptance.json` holds the evidence and `outputs/` the tool's JSON for the
21 fail-before cases.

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

- a test out of those that passed with the change, as before;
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
4. **Counting by name.** Four things, of which three are taken up.
   - A name with one entry that passed and one that did not, both failed
     without the change, was no witness, though the one that passed must
     have failed. Now a name is a witness if more of its entries fail
     without the change than did not pass with it.
   - Such a name gone from the reports was not counted among the tests in
     no report. It is now.
   - A witness is counted as one name where the tests that passed are
     counted by entry. Not changed: said in the output's description and
     under "Limits".
   - A name of XCTest's and one of Swift Testing's could be the same in a
     made-up pair of files. Not taken up: XCTest's names start with `-[`
     and Swift Testing's with a module's name, and no file a toolchain
     writes has the two alike.
5. **A failure's message with an escape character made the report
   unreadable**, and the reason given spoke of a process that died. The
   reader now takes a control character for a space, and the reason says
   what happened to the file. But see Y4: here the file is not left at
   all, so this made no difference to the result. The reason for a missing
   report now names that case beside a process that died.
6. **The receipt still took counts that do not fit.** Right. It refuses
   the four of Y6 now.
7. **The argument filter.** `-vl` and `-ql` list the tests and run none,
   and got through: refused now, with `--disable-xctest`, which `swift
   test` does not take beside the way the tests are run here. An option's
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

## Limits

- **A test that sets out to deceive still can.** To what step 6's report
  lists: a test that skips itself without the change and prints XCTest's
  line that it passed, with no line that it was skipped reaching the
  console. The files alone would give `noTestNotices` for it too.
- **The console's lines are compared, not relied on.** If neither run has
  XCTest's lines for a test, the two agree. A way of running the tests
  that shows none of them leaves this check without effect, and the
  result is then what the files give.
- **A failing Swift Testing test whose message holds a control character
  is never a witness** on this toolchain, since no report is left. This
  is `swift test`'s doing.
- **A count of witnesses is a count of names.** Where two entries share a
  name, one name can stand for two tests. And that two runs have as many
  entries of a name does not show that they are the same tests.
- **A Swift Testing test with arguments is one entry**, as before.
- **A test argument is given back as the user gave it**, but for this
  machine's folders and name.
- **The scan of a touched test file is of its text.** A comment between
  `func` and the name hides a test from it. A test in a block comment is
  found, and then has to have run.
- **`--disable-xctest` is refused for both checks**, since they share the
  list. The mutation check was never run with it.
- **The mutation check still reads the console.**

## Reproducing

```sh
swift build -j 4
python3 experiments/phase1-step7/accept.py run unit printed-quiet printed-noticed printed-skip crash-xctest \
    crash-swift-testing same-name skips-itself skips-without skips-without-printed exits-early \
    split-declaration escape-in-message failing-with tests-not-run added-file tests-only one-left-out
python3 experiments/phase1-step7/accept.py run 888 885 825 827
python3 experiments/phase1-step7/accept.py run mutants-fixture mutants-early
python3 experiments/phase1-step7/accept.py check
```

About fifteen minutes in all. It needs the clone of swift-collections under
`.work/trial/` and the SwiftMutator binary, as step 5 did. `check` ends
with status 1, for Y4 and Y10.
