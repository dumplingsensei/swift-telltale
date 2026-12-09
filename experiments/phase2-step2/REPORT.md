# Phase 2, step 2: the receipt's words

Run on 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64. What this
step had to show was fixed in `ACCEPTANCE.md` before the change, with six
receipts of the tool as it was, in `before/`.

## Result

**W1 to W6 pass**, on the first run.

| Expectation | Result | Evidence |
|---|---|---|
| W1. The heading | pass | Each of the six summaries has "With a small change on each changed line" once, and the old heading nowhere |
| W2. A test passes | pass | "With the change, 129 of 129 tests pass", and so for 58 of 58 and 36 of 36. No summary says "succeed" |
| W3. Nothing but a test passes | pass | The check finds the eight sentences it must and none of the three it must not. In the six receipts' own words: no "score", "safe" or "verified", and a form of "pass" three times, each of a test |
| W4. Nothing else is different | pass | `receipt.json` and `receipt.sarif` are the same bytes as before. Each summary is the one before with the heading and the one word replaced |
| W5. Step 1's other expectations hold | pass | R2, R3, R4, R5, R7, R8 and R10 pass on the six receipts. R9 fails as recorded, and no result has a column. R1 as step 6 has it |
| W6. The unit tests pass | pass | 130 tests in 17 suites |

`acceptance.json` holds the evidence, `before/` the six receipts before the
change and `outputs/` the six after it.

## What was changed

Two strings in `Sources/TelltaleCore/Receipt.swift`, by the owner's
decisions 11 and 12 in `PLAN.md`:

- the heading of the summary's second section, from "With each changed
  line changed" to "With a small change on each changed line";
- "a of b tests succeed" to "a of b tests pass".

`receipt.json` keeps the name of its field for that section,
`withEachLineChanged`, and its schema.

## R6 of step 1 is no longer met, on purpose

R6 kept "pass" out of a receipt altogether. Its check, run on these
receipts, fails for `885`, `888` and `825`, each for the word "pass". That
is the decision and not a fault. From here on the rule is W3: a test
passes, and nothing else does.

W3 is checked by where the word stands. Going back from it to the start of
its sentence, the nearest of a list of words for things that could pass
(test, change, line, build and others) has to be "test" or "tests". So "the
tests show that the change passed" is found, and "129 of 129 tests pass"
is not.

## Two checks made stricter than step 1 had them

A review of step 6 found that two of step 1's checks, which this step runs
again, could pass for less than they say. Both are stricter here. Neither
changes a result.

- R9's check says that no result has a column as soon as one result has
  none. Here it is also checked that none of the twelve has one.
- R1's check of the fail-before section did not look at how many tests
  ran with the change. Here it has to be 129.

## What a review found

One review, by a second model, of this step with the next. Of this step
it found one thing: the check of W3 did not start a sentence where W3
says one starts, in two cases. After a colon with no space behind it, and
at a list item marked with `*`. "For the build, the tests are done:Passed."
was not found. The check now starts a sentence at each, and has both as
sentences it must find. The receipts have neither, and W3's result is the
same.

It also showed sentences the rule cannot find, which is the first limit
below.

## Limits

- **W3 is a rule about words.** It keeps "pass" beside the tests. It
  cannot tell what a sentence means: "the change, unlike the tests,
  passed" and "the build with tests passes" are not found.
- **What a receipt quotes is not looked at**: a reason one of the checks
  gave, a test's name, a line of the project. Those are code spans in the
  summary.
- **Two older runners no longer pass with this tool**: step 1's own, and
  step 6's check X13. Both look for the old heading and for R6 as written.
  This step's runner runs the receipt's checks again.
- The words are looked at again when a receipt is first posted as a
  comment on a pull request, in Phase 3.

## Reproducing

```sh
swift build -j 4
python3 experiments/phase2-step2/accept.py
```

It builds the tool and its unit tests and nothing else, and takes under a
minute. `before/` was made with `accept.py before` at commit `d997282`,
and can only be made again with the tool of that commit.
