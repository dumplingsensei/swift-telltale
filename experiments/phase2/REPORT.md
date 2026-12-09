# Phase 2, step 1: the receipt

Made on 2026-12-09 from outputs of the two checks that are already in this
repository. Nothing was built or run but the tool itself. What the receipt
had to hold was fixed in `ACCEPTANCE.md` before the code was written.

## Result

**Nine of the ten expectations pass. R9 fails as it was written, on
purpose:** it asks for each mutant's column in SARIF, and the receipt gives
the line only. Why is under "Where an expectation was wrong".

The receipt was written, passed all ten, was reviewed, and was then
reworked. The review found faults the ten checks had let through, so the
checks were made stricter too. The table is of the reworked receipt under
the stricter checks.

| Expectation | Result | Evidence |
|---|---|---|
| R1. swift-collections #885 | pass | Without the change: tests fail, 1 cut short, 0 fail, 67 of 129 do not run. 34 lines: 13 blank or comment, 11 with nothing listed, 10 with changes listed; of those 2 proven, 8 unnoticed. 27 changes, 15 caught, 12 not. Each of the 8 lines is in the summary once, with its text and its own changes under it |
| R2. swift-collections #888 | pass | Two tests fail without the change, named. 2 lines, both proven. 4 changes, all caught |
| R3. Step 2's fixture | pass | 8 lines with changes: 2 proven, 4 unnoticed, 2 not determinable, each with its reasons under it in the summary. Without the change: not run |
| R4. Every count has its denominator | pass | In the mutation section of each summary, outside code, every number is "a of b" with a no more than b, or the whole the section opens with, or the whole of a list |
| R5. One screen | pass | 59, 37 and 53 lines; the longest line 149 characters. A list over 20 lines is cut, by a unit test |
| R6. Nothing is called passed | pass | None of the five words in the three receipts' own words, in the summary and in SARIF |
| R7. Unknown is kept apart | pass | In the lists and in SARIF's levels, and the three files agree on how many; a check that judged nothing, of either kind, says so first |
| R8. One commit | pass | Outputs of two commits are refused, exit status 2, nothing written |
| R9. SARIF | **fail** | 2.1.0, 12 results for #885, each at its mutant's file and line, compared with the check's own output. No column |
| R10. Same input, same output | pass | The same bytes twice; no time, host name or absolute path in these three receipts |

`outputs/` holds the three files of each receipt. `outputs/885/receipt.md`
is the one to read first.

## What failed on the way

- **First run, R4.** The table of lines was headed "Of those 10 lines", a
  count with nothing it is out of. It is now "Of those 10 of 34 lines".
- **After the rework, R4 again**, under the stricter check: the table of
  changes was headed "Of the 17 changes listed". It is now "Of the changes
  listed, 17 in all".
- **After the rework, R3**, twice, and both times the check was at fault
  and not the receipt: it looked for a compiler's message at a place where
  the summary wraps it, and it counted a phrase with the space that a wrap
  takes away.

## Where an expectation was wrong

Four of the ten said something that did not hold. None was changed in
`ACCEPTANCE.md`.

- **R9 asks for the column of each mutant.** The mutation tool's column
  counts bytes. SARIF's counts UTF-16 units or code points, so on a line
  with a character outside ASCII before the place, the column would point
  elsewhere. The check's output keeps a line's text without its
  indentation, so the right column cannot be worked out from it. A result
  is placed on its line, and the tool's column is in `receipt.json`. The
  first version gave the byte column, and R9's check passed it, because it
  compared SARIF with the receipt's own copy of the same number. To meet R9
  as written, `telltale mutants` would have to record the column in SARIF's
  unit.
- **R3 says that on line 11 of the fixture "two mutants do not compile and
  two were left out with them".** That is what the source dictates. What
  the check records is one compiler's error and three left out: a build
  reports one of the two, and the line is then left out whole. The receipt
  gives what was recorded.
- **R6 keeps the word "pass" out**, except in a test's name or a line of
  the project. It was written to keep the receipt from calling the *change*
  passed. It also bars the ordinary word for a test, so the receipt says a
  test "succeeds". And the reasons the two checks give are quoted in the
  receipt as they are, and some of them say "pass" of a test ("no test
  passed with the change, so that none fails without it says nothing"). R6
  as written does not except those. The check does not look at what is
  quoted, and so does not see them.
- **R10 says the files hold no absolute path.** The receipt adds none of
  its own, and the three receipts here hold none. It copies lines of the
  project and what the checks recorded, and a line of the project that
  holds a path is copied with it.

## What the review found

One review, by a second model, of the first version. Nine findings, all
confirmed against the code.

1. **Text of the project could change the summary's structure.** A file's
   name made a link; a mutant's text made a heading and an image; a line
   wrapped before `##` became a heading. Now everything that is not the
   receipt's own words is a code span, fenced with more backticks than it
   holds, with line ends made spaces, and a line is never broken inside a
   span.
2. **A survivor hid the unknown mutants on its line.** A line with a
   survivor and a mutant that timed out was counted rightly, and the
   timed-out mutant was in no list and had no SARIF result. Now a line
   lists every change a test did not catch, of either kind.
3. **`--out-dir` followed a link to a folder, and a write that failed left
   part of a receipt**, which then stood in the way of the next run. Now
   the folder has to be a folder, and the three files are written all or
   none.
4. **SARIF could point at the wrong place.** The column, as above. A path
   with a space or `#` was not a valid reference; paths are now
   percent-encoded and given against `%SRCROOT%`. Braces and brackets in a
   message mean something to SARIF and are now escaped.
5. **One table set counts of different things side by side**: the changes a
   test caught beside the lines where a test caught every change, though
   most of those changes are on other lines. Now lines and changes have a
   table each. Changes tried on lines that did not change are mentioned,
   and the proven lines are in `receipt.json`.
6. **An output of another schema was read, and one whose counts do not add
   up.** Both are now refused. So are an option given twice and a value
   that is empty or starts with `--`.
7. **A long change could be shown as the same text twice**, when the two
   texts differ only past where they were cut. What the two have in common
   at the start is now left out before cutting. The same finding said the
   receipt carries paths that are in the project's lines; see R10 above.
8. **The checks were weaker than the report said.** R1 found a mutant's
   text anywhere in the summary; R2 did not count the mutants; R3 did not
   look for reasons in the summary; R4 passed "900 of 2"; R6 passed a
   sentence of the receipt's own with `safe` in a code span; R7 did not
   see finding 2; R9 compared SARIF with a copy of itself; R10 knew few
   paths. Each is now stricter, and R6's check was shown to fail on a
   message with "passed" put into it.
9. **Some sentences said more than was seen.** "The tests notice the
   change" is now "Tests fail without the change"; "a test runs code on
   this line" is now "with nothing changed, code on this line ran", since
   that is from the run of the unchanged code; test arguments are shown one
   by one and not as a command.

Not changed after the review:

- Width is counted in characters, so a line of wide characters can be wider
  on screen than 160 columns.
- R6's check still reads only the three receipts of this step.
- An input is read whole before it is decoded, whatever its size.

## What was built

`telltale receipt [--mutants <file>] [--fail-before <file>] --out-dir <folder>`
writes `receipt.json`, `receipt.md` and `receipt.sarif`. It builds nothing.
It refuses inputs that are not of one commit, one merge base and one set of
test arguments, or not of the schema it reads, and it writes over nothing.

A changed line with mutants is as its worst change: unnoticed if any change
on it survived or was not reached, else not determinable if any is that,
else proven. A changed line for which nothing was listed is counted and is
none of the three.

The summary has two sections, one for each check. For the mutation check: a
table of lines, a table of changes, the lines with a change no test
noticed, and the lines that are not determinable. Under each line is every
change on it that no test caught, with what is known of it or the reason
it gave no answer.

## Wording, which is the owner's to settle

How to word a survivor has been open since step 2. What the summary says
now, for the owner to change:

- The checks are named by what they do: "Without the change" and "With
  each changed line changed". Not "fail-before" and "mutation".
- Without the change: "Tests fail without the change", "No test fails
  without the change", "Not shown this way. Without the change the tests do
  not build, so none of them can say anything", or "Not determinable" with
  the reason.
- A mutant is "a small change", and those of a line are "listed" for it.
- A line where every mutant was killed: "a test caught every change listed
  for the line". A killed mutant: "a test caught it".
- A survivor: "no test noticed it", and under its line one of
  - "no test fails; with nothing changed, code on this line ran";
  - "a test enters the block this is in, and with nothing changed no code
    on this line ran";
  - "no test enters the block this is in";
  - "no test fails; a test enters the block this is in, and whether code on
    this line ran is not known".
- After the list: "A change no test noticed is not proof of a missing test.
  Some changes cannot alter what the code does."
- A test that does not fail is said to "succeed", because of R6. The owner
  may want R6 narrower.

## Not in this step

- **The in-toto statement.** Its predicate has to say `PASSED`, `WARNED` or
  `FAILED` and has no place for "not determinable". Writing it means
  deciding a verdict.
- **One command that runs both checks and writes the receipt.** The receipt
  is made from two files that two commands wrote.
- **Fail-before from the test runner's own report.** Its list of witnesses
  is read from the console, which a test can write to. The receipt shows
  that list as it is given.
- **A column in SARIF**, as under R9.

## Reproducing

```sh
swift build -j 4 && swift test -j 4
python3 experiments/phase2/accept.py     # ends with status 1, for R9
```
