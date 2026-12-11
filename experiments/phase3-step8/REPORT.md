# Phase 3, step 8: the receipt says a thing once

Done on 2026-12-12. What was to change and what would decide was written
in `ACCEPTANCE.md` before the code. The code had one review, and what it
found is dealt with below. Only `receipt.md` changes; the two checks,
`receipt.json` and `receipt.sarif` do not.

## Result

**The comment step 7 found too long fits one screen.** Made again from
step 7's outputs of the runner, the receipt of the replay of 908 has 39
lines where it had 55, so a comment of it would have 42 where it had 58.
966's has 23 where it had 35. The other three are byte for byte what
they were. Each of the five is at most 47 lines, 5 of 5.

Three things changed, as written beforehand:

- A reason that every change in the list of not determinable lines
  shares is given once, with the list's heading. If the receipt already
  gave it for "Nothing was judged", the heading points to it.
- Where every change listed is not determinable, one sentence stands for
  the two tables: "None of them gave an answer: 7 of 7 changes are not
  determinable, on 5 of 5 lines."
- Where no small change was listed, there are no tables.

**Seven of the eight expectations pass. E6 is unknown**, which counts as
not passed: the runner it named cannot run, with the tool before this
step or after it.

| | Expectation | Verdict | What was seen |
|---|---|---|---|
| E1 | 908 has L1 and L2 | pass | The reason once, where it says nothing was judged; the heading "for the reason above"; the seven changes `receipt.json` records, one line each and no reason; the sentence of L2 where the tables were |
| E2 | 966 has L3 | pass | No table, and nothing after the line that says "0 in all" |
| E3 | Nothing else changes | pass | `receipt.md` the same bytes for 3 of 3 (977, 964, 911); `receipt.json` and `receipt.sarif` for 5 of 5 |
| E4 | One screen | 5 of 5 | 977 40, 966 23, 964 38, 911 44, 908 39 lines. Written beforehand: 908 about 39, 966 about 25 |
| E5 | The cases at the edges, in the tool's own tests | pass, but for one word | 153 tests pass. Each case listed has a test. The last says a long shared reason is given "whole"; that holds only up to the lengths at which the receipt cuts any reason (below) |
| E6 | What the earlier receipts' checks say | unknown | `experiments/phase2-step2/accept.py` stops at its first case before any check, before the change and after it (below) |
| E7 | Each count still has its denominator | pass | Every number outside code has its whole, in 5 of 5; no line new in a receipt says "pass", "passed" or "score" |
| E8 | Nothing private | pass | The scan of what this step keeps found nothing |

`check.py` gives E1 to E4 and E7 from the kept `before/` and `after/`.
`check.py --self-test` spoils copies of them in eleven ways and finds
each caught.

## Where an expectation was wrong

- **E6 named a runner that no longer runs.** Four of its six cases read
  an output of fail-before in a form the tool has refused since step 9
  of Phase 1, and the runner ends at the first. I wrote E6 without
  running it. In its place, the two cases the tool still reads were made
  before and after: `fixture` is the same, and `nothing-judged` has L2's
  sentence for its two tables, 24 lines where it had 34, with
  `receipt.json` and `receipt.sarif` the same. That was done by hand and
  is not kept, so E6 stays unknown.
- **E5's "whole" is wrong past the receipt's cuts.** The receipt cuts a
  reason at 400 characters and a word with no space in it at 140, and
  marks each cut with "…"; the whole text is in `receipt.json`. A shared
  reason is cut the same way. The tests say so: one for a reason under
  both lengths, given whole, and one for each cut. Before this step a
  reason written beside a change was cut at 300.
- **E4's "n of 5." is a stray fragment.** It is left as written.

## What the review found

One review, of the first commit of the code. All five findings were
faults, and are put right in the second.

- **A line could be broken inside a code span.** Where a line is broken
  for length, backticks were counted by Swift character, and a backtick
  with a combining mark after it is not one. A reason that began with
  such a mark, given with the heading, came out with a line that began
  with `#`, which Markdown reads as a heading. The fault was in the
  receipt before this step, for the reason of "Nothing was judged" too.
  Backticks are now counted as Markdown reads them, and a test has the
  case. It matters more for the next step: a pull request from a fork
  can put words of its choosing in a compiler's message.
- **A change with no recorded reason was counted as sharing one.** Only
  recorded reasons are given once now, and "the reason above" is said
  only of a reason the run recorded.
- **The test of a long reason did not reach the cuts.** See above.
- **`check.py` passed receipts that were wrong**, in four ways the
  review showed. It now compares the list with what `receipt.json`
  records, counts every line, takes a table in any form, and looks at
  the whole receipt for denominators.
- **The test of both tables looked at part of each.** It now has every
  row.

## What decides

"All pass" does not apply as written, since E6 is unknown. Its other
rules, for E3 and E4, do not apply either: both pass. The step after
this one is already the owner's choice, pull requests from forks
(decision 31).

## Not done

- **The copy's comments are not made again**, as said beforehand. Its
  pin is where step 7 left it.
- **One change reads "1 of 1 changes are not determinable".** L2's
  sentence is used as written, and does not change for one.

## What this step leaves

- `ACCEPTANCE.md`, and this report.
- `before/` and `after/`: the three files of each of the five receipts.
- `check.py`, with its self-test.
- In the tool: `Receipt.swift`, and in `ReceiptTests.swift` ten tests
  more and one earlier test changed for L3.
