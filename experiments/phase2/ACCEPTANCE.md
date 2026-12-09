# Phase 2, step 1: the receipt, put together from the two checks' outputs

Written on 2026-12-09, before the code. If an expectation below turns out to
be wrong, the report says so. It is not changed here after the fact.

## What is to be built

`telltale receipt --mutants <file> --fail-before <file> --out-dir <folder>`.
It reads the JSON that `telltale mutants` and `telltale fail-before` wrote
for one commit and writes:

- `receipt.json`: everything below, for a program to read;
- `receipt.md`: a summary for a reviewer, to fit on one screen;
- `receipt.sarif`: the lines no test noticed, as annotations GitHub can show
  in a diff.

It builds nothing and runs nothing. Either input may be left out, and the
receipt then says that check was not run.

The plan also names an in-toto test-result statement. It is not part of
this step. That predicate has to say `PASSED`, `WARNED` or `FAILED` and has
no place for "not determinable", so writing it means deciding a verdict,
which the plan leaves to a policy. The owner decides whether and how.

## What a receipt says

From the plan: commands run and their results, lines proven, lines
unnoticed, and not determinable with reasons.

A changed line that has mutants is one of three, taking the worst of its
mutants:

- **unnoticed**: some mutant on it survived or was not reached;
- **not determinable**: none of that, and some mutant is not determinable;
- **proven**: every mutant on it was killed.

A changed line with no mutant is none of the three. It is counted, and the
receipt says nothing was tried on it.

The receipt gives no verdict on the change. It has no "passed" and no
score.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed. The inputs are
outputs already in this repository.

**R1. swift-collections #885**, from `experiments/phase1-step4/outputs/885.json`
and `experiments/phase1-step5/outputs/885.json`. The receipt has:

- fail-before: the tests notice the change; 1 test cut short, 0 fail, 67 of
  129 not run without it;
- 34 changed lines in source files: 13 blank or comment, 11 code with no
  mutant, 10 with mutants;
- of the 10: 2 proven, 8 unnoticed, 0 not determinable;
- 27 mutants: 15 killed, 12 survived;
- the 8 unnoticed lines listed with file, line, the line's text, and each
  surviving change.

**R2. swift-collections #888**, from the same two folders: fail-before says
2 tests fail without the change, and names them; 2 changed lines, both
proven; 4 mutants, all killed; no unnoticed line.

**R3. Step 2's fixture** (`experiments/phase1-step4/outputs/fixture.json`,
with no fail-before input): 33 changed lines, 8 with mutants. Of the 8: 2
proven (lines 19 and 28), 4 unnoticed (5, 16 and 32 have a survivor, and 23
has two mutants no test reached), 2 not determinable (11, where two mutants
do not compile and two were left out with them, and 17, whose mutant timed
out). Both of those are listed with their reasons. The fail-before section
says the check was not run.

**R4. Every count has its denominator.** In `receipt.md`, wherever a number
of lines or mutants is given, the number it is out of is on the same line
or in the same table.

**R5. One screen.** For R1, R2 and R3, `receipt.md` is at most 60 lines,
and no line is longer than 160 characters. A receipt with more than 20
unnoticed lines lists 20 and says how many more there are.

**R6. Nothing is called passed.** The words "pass", "passed", "score",
"safe" and "verified" are not in `receipt.md` or in the SARIF messages,
except as part of a test's own name or a line of the project's code.

**R7. Unknown is kept apart.** A mutant that is not determinable is never
counted as proven or as unnoticed, in any of the three files. An input
whose check judged nothing (`status: nothingJudged`, or fail-before
`notDeterminable`) gives a receipt that says so first, with the reason.

**R8. The two inputs have to be of one commit.** Inputs whose commit, merge
base or test arguments differ are refused, with exit status 2 and nothing
written.

**R9. SARIF.** `receipt.sarif` is SARIF 2.1.0. For R1 it has 12 results,
one for each surviving change, each with the file, line and column of the
mutant. A mutant that is not determinable has a result of level `note`; a
killed mutant has none.

**R10. Same input, same output.** Run twice on the same inputs, the three
files are the same bytes. They hold no time, no host name and no absolute
path.

## What decides

All pass: the receipt is the tool's output, and the wording goes to the
owner, who has not seen it yet. The wording of a survivor has been open
since step 2.

Anything fails: fix and run again, and say in the report what failed first.
