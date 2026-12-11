# Phase 3, step 8: the receipt says a thing once

Written on 2026-12-12, before the code. If an expectation below turns out
to be wrong, the report says so. It is not changed here after the fact.

## Why

Step 7 set a comment at one screen, 50 lines, and one of its five was 58:
the replay of pull request 908 of `apple/swift-argument-parser`. Its
receipt has 55 lines. In it one reason is written eight times, once
where it says nothing was judged and once more for each of seven small
changes, and two tables give the same nought four times. The replay of
966 has two tables of "0 of 0" for small changes of which there are
none. The owner chose to shorten the receipt before the step for pull
requests from forks (decision 31).

## What is to change

Only `receipt.md`, and only in the part headed "With a small change on
each changed line". `receipt.json` and `receipt.sarif` are not changed,
nor are the two checks.

**L1. A reason every listed change shares is given once.** Where the
list of lines that are not determinable holds two changes or more, and
every change of every line in it has the same recorded reason, the
reason is written once, with the list's heading, and no change's own
line repeats it:

    **Not determinable on 5 of 5 lines, each change for one reason:** `<the reason>`

    - `<file>:<line>` `<the line's text>`
      - `<before>` to `<after>`

If that reason is word for word the one the receipt already gave for
"Nothing was judged", it is not quoted a second time, and the heading
reads:

    **Not determinable on 5 of 5 lines, each change for the reason above:**

"Every change" counts the changes of lines the list leaves out for
length too. With one change in the list, or with two reasons among its
changes, the list is as it was: each change with its own reason.

**L2. When every change listed is not determinable, one sentence stands
for the two tables.** Where small changes were listed and all of them
are not determinable, the two tables are left out, and in their place
is:

    None of them gave an answer: 7 of 7 changes are not determinable, on 5 of 5 lines.

with the receipt's own counts. Both counts keep their denominators, and
not determinable is still said in those words.

**L3. When no small change was listed, there are no tables.** The line
before them already says "for 0 of 7 small changes were listed, 0 in
all". Nothing stands in their place.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed. The inputs
are step 7's outputs of the two checks as the runner gave them,
`experiments/phase3-step7/runner/<pull request>/`, for 977, 966, 964,
911 and 908. A receipt is made from each with the tool as it is before
this step and kept in `before/`, and with the tool after it and kept in
`after/`.

**E1. 908 has L1 and L2.** Its receipt gives the reason once, where it
says nothing was judged; the list's heading says "for the reason above";
each of the seven changes is one line with no reason; and the sentence
of L2 stands for the tables, with 7 of 7 and 5 of 5.

**E2. 966 has L3.** Its receipt has no table.

**E3. Nothing else changes.** For 977, 964 and 911, `receipt.md` after is
byte for byte what it was before. For all five, `receipt.json` and
`receipt.sarif` after are byte for byte what they were before.

**E4. One screen.** Each of the five receipts after is at most 47 lines,
so that a comment made of it, which has three lines more, is at most 50.
n of 5. Written before the code: 908 is expected at about 39, and 966 at
about 25.

**E5. The cases at the edges, in the tool's own tests.** `swift test`
passes, with tests that are new in this step for each of:

- two or more changes with one reason, which is not the reason for
  "nothing was judged": the reason is with the heading, once;
- the same, where it is that reason: "for the reason above";
- one change in the list: its reason stays on its own line;
- two reasons among the changes: each change keeps its own;
- every change not determinable in a run that did judge: the sentence
  of L2, and no table;
- some changes not determinable and some not: both tables, as before;
- a shared reason too long for one line: it is still given once, and
  whole.

**E6. What the earlier receipts' checks say.** The runner of step 2 of
Phase 2, `experiments/phase2-step2/accept.py`, is run before the code
and after it. A check of it that passed before and does not after is
named, with the reason. One that fails for anything but L1, L2 or L3 is
a fault. That runner has a case in which nothing was judged, so some
are expected.

**E7. Each count still has its denominator**, and no receipt after says
"pass", "passed" or "score" where it did not before. Checked on the five
receipts in `after/`.

**E8. Nothing private** in what is kept.

## What decides

All pass: the receipt is as short as this step can make it by saying a
thing once. The next step is pull requests from forks.

E4 fails for a receipt: the report says which part of it is still long.
The owner decides whether more is cut, or whether 50 is the wrong bound.

E3 fails: the change did more than it was to. It is put right before
anything else.

## Known beforehand, and not covered

- **The comments in the copy are not made again.** The copy's pin stays
  where step 7 left it, and its five comments stay as they are. What a
  comment would be is counted from the receipt, three lines more, as
  step 7 found.
- **A reason shared by most changes and not all** is still written for
  each. So is the wording of a change no test noticed, which is one
  line each.
- **The receipt of this repository's own pull request for this step** is
  made by the tool of the base branch, as always, and so shows nothing
  of the change.
