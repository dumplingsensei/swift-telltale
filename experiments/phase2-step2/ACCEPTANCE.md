# Phase 2, step 2: the receipt's words

Written on 2026-12-09, before the change. If an expectation below turns out
to be wrong, the report says so. It is not changed here after the fact.

## Why

The owner read the receipt of step 1 and decided two things about its
words (decisions 11 and 12 in `PLAN.md`).

1. **The words stand, but for one heading.** "With each changed line
   changed" is hard to read. It becomes "With a small change on each
   changed line".
2. **A test may be said to pass.** R6 of step 1 kept "pass" and "passed"
   out of the receipt altogether, so that nothing in it could read as a
   verdict on the change. That was wider than its purpose. XCTest and
   Swift Testing say that a test passed, a reader holds the receipt
   against their output, and "129 of 129 tests succeed" makes that reader
   stop. The receipt already quotes reasons of the two checks that say
   "passed" of a test. The rule is narrowed: a test passes, and nothing
   else does.

R6 as step 1 wrote it is not met by the receipt after this change, on
purpose. `experiments/phase2/ACCEPTANCE.md` is left as it is. The rule
below takes its place from here on.

## What is to be changed

In `telltale receipt`:

- the heading of the summary's second section;
- "With the change, a of b tests succeed." becomes "With the change, a of
  b tests pass.", in the two results of fail-before that have it.

Nothing else: not `receipt.json`, whose field for that section keeps its
name, and not `receipt.sarif`.

## What was made first

`before/` holds six receipts made by the tool as it was before the change
(commit `d997282`), with `accept.py before`. Their inputs are in this
repository: step 4's outputs of `telltale mutants`, and step 6's of
`telltale fail-before`.

| Receipt | Mutation check | Fail-before |
|---|---|---|
| `885` | swift-collections #885 | the same, `testsNotice` |
| `888` | swift-collections #888 | the same, `testsNotice` |
| `825` | none | swift-collections #825, `noTestNotices` |
| `fixture` | step 2's fixture | none |
| `fail-before-unknown` | none | a change of tests only, `notDeterminable` |
| `nothing-judged` | a baseline that cannot be blamed | none |

Two things were tried on them before this was written, since the runner
had to be written to make them. Step 1's checks, with the old heading,
give on these six what W5 expects of them after the change. And the check
of W3 tells the sentences of W3c apart. Neither says anything of the tool
after the change.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed. They are
checked on the same six receipts made again after the change.

**W1. The heading.** Each of the six summaries has the line
`## With a small change on each changed line` once, and none has "With
each changed line changed".

**W2. A test passes.** The summaries of `885`, `888` and `825` say "With
the change, a of b tests pass.", with the numbers they had: 129 of 129, 58
of 58 and 36 of 36. No summary has a form of "succeed" in its own words.

**W3. Nothing but a test passes.** A receipt's own words are its summary
with the code spans taken out, and the rule descriptions and messages of
its SARIF with what they quote taken out, as step 1's check of R6 takes
them. In those words, of all six receipts:

- *a.* "score", "safe" and "verified" are nowhere.
- *b.* A form of "pass" (pass, passes, passed, passing) is there only
  where a test is what passes. That is checked so: going back from the
  word to the start of its sentence, the nearest of the words *test,
  tests, change, changes, line, lines, commit, code, project, build,
  check, checks, receipt, request, it* is "test" or "tests". If none of
  them comes before it in the sentence, that is not met. A sentence starts
  after a full stop, a question mark, an exclamation mark or a colon, at a
  blank line, at a heading, at a list item, and at a cell of a table.
- *c.* The check has to tell the two apart, or it shows nothing. It must
  find each of: "The change passed.", "It passed.", "Passed.", "The tests
  show that the change passed.", "This line passed its tests.", "With the
  change, the build passes.", "A safe change.", "Score: 3 of 4." And it
  must find nothing in: "With the change, 129 of 129 tests pass.", "No
  test passed with the change.", "Every test passes without the change."

**W4. Nothing else is different.** For each of the six: `receipt.json` and
`receipt.sarif` are the same bytes as in `before/`. `receipt.md` is the
text of `before/` with the heading replaced and "tests succeed." replaced
by "tests pass.", and no other difference, where a line is broken
included.

**W5. Step 1's other expectations hold.** Step 1's checks, told the new
heading, and run on all six receipts where a check goes over the receipts
(step 1 had three): R2, R3, R4, R5, R7, R8 and R10 pass.
R9 fails, with the words step 1 recorded for it: no result has a column,
and that is all that is wrong. R1, as step 6 has it: the mutation section
of `885` is the one step 1 recorded, and its other section has tests
failing without the change, the two of step 6's X2 named, none in no
report.

**W6. The unit tests pass.**

## What decides

All pass: the receipt's words are settled until they are seen as a comment
on a pull request, in Phase 3.

W4 fails: something else changed. Find it and undo it, or say in the
report why it had to change.

Anything else fails: fix and run again, and say in the report what failed
first.

## Known beforehand, and not covered

- **W3b is a rule about words, not about meaning.** It cannot tell "no
  test passes, so the change is fine" from a sentence about tests. It
  keeps the word beside the tests, and that is all.
- **What the receipt quotes is not looked at**, as in step 1: a reason
  given by one of the two checks, a test's name, a line of the project.
- **Two runners stop passing with the tool after this change.** Step 1's
  own, which reads an output schema the tool no longer reads, and step
  6's check X13, which runs step 1's checks as they were: both look for
  the old heading, and R6 as written finds "pass". This step's runner
  runs those checks again.
- **The summary `telltale fail-before` prints** already says "passed" of
  tests, and is not a receipt. It is not changed and not checked here.
