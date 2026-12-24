# Sort sheet of step 5: the template

This is a template. A filled one is `sheet.md`, which the harness makes
from it: it fills what is in {braces}. Nothing here or in `sheet.md`, as
the harness makes it, says what a receipt shows. The rules are in
`RULES.md`.

## How to sort

Read each receipt as the pull request's reviewer would, with the pull
request open beside it, from row 1 down. Then give three answers.

| Question | Answers |
|---|---|
| **Do**: what I would do with it | **act**: because of the receipt I would do at least one thing I would not have done from the diff and a passing run of the tests |
| | **lean**: nothing to act on, and I would read less of the change because of what it says, and would believe it |
| | **nothing**: it would not change what I do or read |
| | **unreadable**: I could not tell what it says about this change, or would not read it at its length |
| **Wrong**: is something in it false, or does it point the wrong way | **yes**, **no** (so far as I looked) or **not looked** |
| **Words**: how it reads | **clear** |
| | **misleading**: a sentence reads as if a test had passed, or as if the change were covered or checked, where nothing was judged; or what comes first gives another picture than what follows |
| | **not read** |

- Write in this file, and not in a message. Stop and go on another day
  as you like.
- "Read" is your own mark that you read the receipt to its end.
- Leave an answer empty rather than guess. An empty one is asked about,
  and until each is given the sort is incomplete.
- No model sorts, proposes an answer, or reads a receipt before the
  answers are committed.
- A row with "no receipt" is not sorted.

**The note must have**, for *act*, the line or the sentence, and what
you would do; for *wrong: yes*, what is wrong, in each receipt where you
find it; for *misleading*, which sentence. Otherwise it may be empty.

## The rows

The three lines below are made up, and show the form alone.

| Row | Package | Pull request | Receipt | Read | Do | Wrong | Words | Note |
|---:|---|---|---|:---:|---|---|---|---|
| {1} | {owner/package} | [{number}]({address}) | [rows/{01}/receipt.md](rows/{01}/receipt.md) | [ ] | | | | |
| {2} | {owner/package} | [{number}]({address}) | [rows/{02}/receipt.md](rows/{02}/receipt.md) | [ ] | | | | |
| {3} | {owner/package} | [{number}]({address}) | no receipt: {reason} | - | - | - | - | - |

## The forms no row showed (Z5)

**Fill this in only after the answers above are committed.** These are
receipts of made packages, and one of made-up outputs (`mixed-line`),
under `regression/expected/receipt/`, with the words the tool writes now. Answer for the words alone. They are in
no count of the sort. The harness marks under "Shown by a row" the forms
that a receipt above has, and those need no answer here.

A form is what the receipt says first, together with fail-before
noticing or not run. That makes 15, and 3 of the 15 have a kept receipt.

| Says first | Fail-before | Kept receipt | Shown by a row | Read | Words | Note |
|---|---|---|---|:---:|---|---|
| some unnoticed | notices | [mixed-line](../../regression/expected/receipt/mixed-line/receipt.md) | {yes or no} | [ ] | | |
| some unnoticed | not run | [removed-calls](../../regression/expected/receipt/removed-calls/receipt.md) | no | [ ] | | |
| some listed, none unnoticed | notices | none | {yes or no} | - | - | |
| some listed, none unnoticed | not run | none | no | - | - | |
| none could be determined | notices | none | {yes or no} | - | - | |
| none could be determined | not run | none | no | - | - | |
| none listed | notices | none | {yes or no} | - | - | |
| none listed | not run | none | no | - | - | |
| every line a comment | notices | none | {yes or no} | - | - | |
| every line a comment | not run | none | no | - | - | |
| no line in a source file | notices | none | {yes or no} | - | - | |
| no line in a source file | not run | none | no | - | - | |
| nothing judged | notices | none | {yes or no} | - | - | |
| nothing judged | not run | none | no | - | - | |
| not run | notices | [fail-before-alone-tests-notice](../../regression/expected/receipt/fail-before-alone-tests-notice/receipt.md) | no | [ ] | | |

The other 10 kept receipts have fail-before with another answer. With
them 6 of the 8 things a receipt says first can be read somewhere. "None
could be determined" and "none listed" have no kept receipt at all. The
15 above are what Z5 asks for; these 10 are read beside them.

| Says first | Fail-before | Kept receipt | Read | Words | Note |
|---|---|---|:---:|---|---|
| some unnoticed | does not build without the change | [fixture](../../regression/expected/receipt/fixture/receipt.md) | [ ] | | |
| some listed, none unnoticed | does not build without the change | [p3-source](../../regression/expected/receipt/p3-source/receipt.md) | [ ] | | |
| every line a comment | not determinable | [p3-comment-only](../../regression/expected/receipt/p3-comment-only/receipt.md) | [ ] | | |
| no line in a source file | not determinable | [p3-tests-only](../../regression/expected/receipt/p3-tests-only/receipt.md) | [ ] | | |
| no line in a source file | not determinable | [p3-text-only](../../regression/expected/receipt/p3-text-only/receipt.md) | [ ] | | |
| nothing judged, no time left | not determinable | [no-time-left](../../regression/expected/receipt/no-time-left/receipt.md) | [ ] | | |
| nothing judged, out of time | not determinable | [over-the-limit](../../regression/expected/receipt/over-the-limit/receipt.md) | [ ] | | |
| not run | no test notices | [fail-before-alone-no-test-notices](../../regression/expected/receipt/fail-before-alone-no-test-notices/receipt.md) | [ ] | | |
| not run | does not build without the change | [fail-before-alone-does-not-build](../../regression/expected/receipt/fail-before-alone-does-not-build/receipt.md) | [ ] | | |
| not run | not determinable | [fail-before-alone-not-determinable](../../regression/expected/receipt/fail-before-alone-not-determinable/receipt.md) | [ ] | | |

## Tallies

Filled in by the harness after the answers are committed. A dash is
where a column does not apply.

| | (a) of N rows attempted | (b) of K receipts that list a change no test noticed |
|---|---:|---:|
| act | {n} of {N} | {n} of {K} |
| lean | {n} of {N} | {n} of {K} |
| nothing | {n} of {N} | {n} of {K} |
| unreadable | {n} of {N} | {n} of {K} |
| no receipt | {n} of {N} | - |
| wrong: yes | {n} of {N} | {n} of {K} |
| wrong: no | {n} of {N} | {n} of {K} |
| wrong: not looked | {n} of {N} | {n} of {K} |
| words: clear | {n} of {N} | {n} of {K} |
| words: misleading | {n} of {N} | {n} of {K} |
| words: not read | {n} of {N} | {n} of {K} |

The same table for each package: {package}, {package}, {package}.

- How the run stopped: {the tenth such receipt, 48 rows, or the end of
  the sample}, after {N} rows. K of N: {K} of {N}. If at the tenth,
  (K-1) of (N-1): {K-1} of {N-1}.
- Outcomes: O1 {n}, O2 {n}, O3 {n}, O4 {n}, of {N}.
- "Wrong: yes" of all receipts sorted: {n} of {receipts}.
- Second runs of fail-before: the same {n}, a flake {n}, unknown {n}, of
  {second runs}.
- Z5: {pass, fail or unknown}. Forms not seen: {forms}.
- The end reached: {1 to 5}. Holds: {none, C5, the words}.

## Signed off

The answers were finished on {date}, by the owner.
