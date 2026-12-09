# Phase 2, step 1: the receipt

Made on 2026-12-09 from outputs of the two checks that are already in this
repository. Nothing was built or run but the tool itself. What the receipt
had to hold was fixed in `ACCEPTANCE.md` before the code was written.

## Result

**R1 to R10 pass**, on the second run of the checks. On the first, R4
failed: the table of lines was headed "Of those 10 lines", a count with
nothing it is out of. It is now "Of those 10 of 34 lines".

| Expectation | Result | Evidence |
|---|---|---|
| R1. swift-collections #885 | pass | Fail-before: the tests notice, 1 cut short, 67 of 129 not run. 34 lines: 13 blank or comment, 11 nothing tried, 10 with a change tried; of those 2 proven, 8 unnoticed. 27 mutants, 15 killed, 12 survived. The 8 lines are listed with their text and changes |
| R2. swift-collections #888 | pass | Two tests fail without the change, named. 2 lines, both proven |
| R3. Step 2's fixture | pass | 8 lines with mutants: 2 proven, 4 unnoticed, 2 not determinable with their reasons. Fail-before: not run |
| R4. Every count has its denominator | pass | In the mutation section of each summary |
| R5. One screen | pass | 54, 29 and 45 lines; none over 160 characters. A list over 20 lines is cut, by a unit test |
| R6. Nothing is called passed | pass | None of the five words in the receipts' own words |
| R7. Unknown is kept apart | pass | In the lists, in SARIF's levels, and for a check that judged nothing |
| R8. One commit | pass | Outputs of two commits are refused, exit status 2, nothing written |
| R9. SARIF | pass | 2.1.0, 12 results for #885, each at its mutant's place |
| R10. Same input, same output | pass | The same bytes twice; no time, host name or absolute path |

`outputs/` holds the three files of each receipt. `outputs/885/receipt.md`
is the one to read first.

## What was built

`telltale receipt [--mutants <file>] [--fail-before <file>] --out-dir <folder>`
writes `receipt.json`, `receipt.md` and `receipt.sarif`. It builds nothing.
It refuses inputs that are not of one commit, one merge base and one set of
test arguments, and it writes over nothing.

A changed line with mutants is as its worst change: unnoticed if any change
on it survived or was not reached, else not determinable if any is that,
else proven. A changed line on which nothing was tried is counted and is
none of the three.

The summary has two sections, one for each check, and for the mutation
check a table of lines and changes, then the lines no test noticed with
what is known of each change, then the lines that are not determinable
with their reasons.

## Wording, which is the owner's to settle

How to word a survivor has been open since step 2. What the summary says
now, for the owner to change:

- The checks are named by what they do: "Without the change" and "With
  each changed line changed". Not "fail-before" and "mutation".
- A killed mutant: "a test failed for every change".
- A survivor: "no test noticed a change", then one of
  - "a test runs code on this line, and none fails";
  - "a test enters the block this is in, and none runs code on this line";
  - "no test runs the block this is in";
  - "a test enters the block this is in, and none fails; whether one runs
    code on this line is not known".
- After the list: "A change no test noticed is not proof of a missing test.
  Some changes cannot alter what the code does."
- A test that succeeds is said to "succeed", because R6 keeps "pass" out.
  That rule was written to keep the receipt from calling the *change*
  passed, and it also bars the ordinary word for a test. The owner may want
  it narrower.

## Not in this step

- **The in-toto statement.** Its predicate has to say `PASSED`, `WARNED` or
  `FAILED` and has no place for "not determinable". Writing it means
  deciding a verdict.
- **One command that runs both checks and writes the receipt.** The receipt
  is made from two files that two commands wrote.
- **Fail-before from the test runner's own report.** Its list of witnesses
  is read from the console, which a test can write to. The receipt shows
  that list as it is given.

## Reproducing

```sh
swift build -j 4 && swift test -j 4
python3 experiments/phase2/accept.py
```
