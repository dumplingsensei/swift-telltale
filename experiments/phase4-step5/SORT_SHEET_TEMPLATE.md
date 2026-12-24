# Sort sheet of step 5: the template

This is a template, and the harness fills what is in {braces}. It has two
parts. Part one, "How to sort", "The rows" and "Finished", becomes
`sheet.md`, and is all the owner is given before the sort. It says
nothing of what a receipt shows. Part two is made only after the answers
in part one are committed: the forms become `sheet-forms.md`, and the
tallies go into the report. The rules are in `RULES.md`.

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
- "Not looked" is not "no", and "not read" is not "clear". Neither counts
  in favour.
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

## Finished

{Date}, by the owner. Every row with a receipt has its three answers:
{yes, or the rows that do not}.

---

*Part two. Not given to the owner before the answers above are
committed.*

## The forms (Z5)

What a receipt says first has eight forms. The harness marks as read
those of a receipt above whose words were answered "clear" or
"misleading", and they need no answer here. For the others, read the
receipt named, which is of a made package or of made-up outputs, and
answer for the words alone. They are in no count of the sort.

| Says first | Read above | Receipt to read | Read | Words | Note |
|---|---|---|:---:|---|---|
| some unnoticed | {yes or no} | [mixed-line](../../regression/expected/receipt/mixed-line/receipt.md) | [ ] | | |
| some listed, none unnoticed | {yes or no} | [p3-source](../../regression/expected/receipt/p3-source/receipt.md) | [ ] | | |
| none could be determined | {yes or no} | {made from `regression/expected/mutants/sorted-otherwise/mutants.json`} | [ ] | | |
| none listed | {yes or no} | {made from `regression/expected/mutants/unchanged-line/mutants.json`} | [ ] | | |
| every line a comment | {yes or no} | [p3-comment-only](../../regression/expected/receipt/p3-comment-only/receipt.md) | [ ] | | |
| no line in a source file | {yes or no} | [p3-tests-only](../../regression/expected/receipt/p3-tests-only/receipt.md) | [ ] | | |
| nothing judged | {yes or no} | [over-the-limit](../../regression/expected/receipt/over-the-limit/receipt.md) | [ ] | | |
| not run | no | [fail-before-alone-tests-notice](../../regression/expected/receipt/fail-before-alone-tests-notice/receipt.md) | [ ] | | |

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
| an answer missing | {n} of {N} | {n} of {K} |

The same table for each package: {package}, {package}, {package}.

- How the run stopped: {at the tenth such receipt, or after all 48 rows},
  after {N} rows. K of N: {K} of {N}. If at the tenth, (K-1) of (N-1):
  {K-1} of {N-1}.
- Outcomes: O1 {n}, O2 {n}, O3 {n}, O4 {n}, O5 {n}, of {N}.
- "Wrong: yes" of all receipts sorted: {n} of {receipts}.
- "Act" among the K, by package: {n}, {n}, {n}.
- Second runs of fail-before: the same {n}, a flake {n}, a disagreement
  {n}, unknown {n}, of {second runs}.
- T1 to T10: {pass, fail or unknown for each}.
- The end reached: {1 to 6}.
- C5, for itself: {a flake seen in n rows, a disagreement in n, or
  neither}.
- Z5, for itself: {pass, fail or unknown}. Forms not read: {forms}.
