# Phase 3, step 5: a reason that fits on its line is one code span

Written on 2026-12-11, before the code. If an expectation below turns out
to be wrong, the report says so. It is not changed here after the fact.

## Why

Two things are open after step 4, and one change can serve both.

**The receipt cuts a reason that would fit.** Where a check judged
nothing, the summary gives its reason after "**Not determinable.**" or
"**Nothing was judged.**", as code spans. A reason longer than 100
characters is cut into several spans, so that the line can be broken
between them. The reason of a change with nothing to undo is 104
characters, and every comment of steps 3 and 4 shows it as two spans,
`` `…so there is nothing` `to undo` ``, on a line that would have been
127 characters whole, where a line of the summary may be 150.

**Two things of the cache have not been seen.** A telltale from the
cache has not checked a change with source lines, and `caches.yml` has
not been started by a change to `Sources/` alone. This step changes
`Sources/` and no file of the setup, so its own pull request and its
merge show both.

**And the two checks were slow once.** In step 4's run 3, with telltale
from the cache, they took 6.9 and 6.0 seconds, where they took 1.9 and
2.5 in a run that had built telltale first. This step does not look into
why. Its report's pull request is one more run of the same kind, and
says only whether it is seen again.

## What is to be built

In `Receipt.swift`, a reason after "**Not determinable.**" or "**Nothing
was judged.**" is one code span where the whole line fits in the width
the summary's lines are broken at. Where it does not, it is cut as it is
now. The width is the one `wrapped` uses, named once. Nothing else that
is quoted changes: the reason given for one small change, in its list,
is cut as it is now.

New unit tests go through what the tool before this step already has,
`Receipt(...).markdown()`, so that they build without this step's change
and fail there.

The step changes `Sources/TelltaleCore/Receipt.swift`, a test file, and
files under `experiments/phase3-step5/`. No file of the setup, no
workflow and no manifest.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed.

**Q1. The unit tests pass**, with new ones. Each new test fails with
`Receipt.swift` as main has it, which is tried on this machine.

**Q2. Only the reasons change.** A receipt is made of every output of
the two checks kept in this repository, alone, and of each pair kept
together, by main's tool and by this step's. For each:
`receipt.json` and `receipt.sarif` are the same bytes. In `receipt.md`,
a line differs only if it starts with "**Not determinable.**" or
"**Nothing was judged.**" and main's tool cut its reason into more than
one span, and the lines that continued it, if any. Where an output
cannot be read, both tools fail on it with the same message. The count
of receipts compared, and of those that differ, is given.

**Q3. No line is made longer than the width.** Of the receipts of Q2,
no line that this step changes is longer than 150 characters. No
summary has more lines than main's makes of the same outputs.

**Q4. Main's tool on this step's change, on this machine.** `telltale
mutants` and `telltale fail-before` of main, run on this step's head
commit against main: their results are written down before the push.
`telltale fail-before` is expected to say that tests fail without the
change, since the new tests fail with `Receipt.swift` as main has it.

**Q5. This step's own pull request, run 1.** The setup takes all three
tools from the cache and makes nothing: telltale is main's. The run ends
well and posts one comment. The verdict of each small change in the
`mutants.json` it keeps is the one Q4 gave, n of n, and `telltale
fail-before` gives the result Q4 gave. Its comment is made by main's
tool and shows the reason it has, if any, as main's tool cuts it: that
is not judged here.

**Q6. The merge starts `caches.yml`, run 2.** Of the files the merge
changes, only `Sources/` is among those that start it. It ends well,
says it made telltale and found the other two, and keeps telltale's
cache under the key written down before the merge from the step's head
commit.

**Q7. The report's pull request, run 3.** Opened after run 2 has ended
and its cache is in the list. It changes no source file. The setup finds
telltale under the key of Q6 and makes nothing. Its comment gives the
reason of a change with nothing to undo as one code span: the first time
this step's receipt is seen on GitHub.

**Q8. The two checks in run 3, written down.** The time from the step's
start to the line that says `telltale mutants` ended, and from there to
the line for `telltale fail-before`. Both at most 3.5 seconds: the slow
checks are not seen again. Either at least 5 seconds: they are. Else:
neither is said.

**Q9. Nothing private** in what is kept.

**Q10. The runs on GitHub were few.** Three at most, and three are
planned: Q5, Q6 and Q7.

## What decides

All pass: a reason that fits on its line reads as one, and the two parts
of the cache that had not been seen work.

Q2 or Q3 shows a difference not named in them: that is a fault of this
step. Fix it and say what it was.

Q5 gives a verdict other than Q4's for some small change: say which, and
whether it is the runner or the tool. The step is not judged on time.

Q6 does not start, or keeps another key: find out why before run 3.

Q8 cannot say why the checks were slow. What each explanation in sight
predicts, against step 4's run 3, which had both checks slow:

| Explanation | First check | Second check | Steps before them |
|---|---|---|---|
| Something done once on a runner, such as a first compile that later ones reuse, or a first start of an executable new to it | slow | fast | as usual |
| Something done in each check, with nothing on the runner to reuse, such as each clone compiling its manifest without a cache | slow | slow | as usual |
| A slower runner | slow | slow | slow too |

Step 4's run 3 had both slow and its setup at 22 seconds, as in its
other runs. That fits the second row, and not the first. One run does
not tell the second row from the third.

## Known beforehand, and not covered

- **Run 1's comment is made by main's tool**, which still cuts the
  reason. A pull request is checked with the tool of its base branch.
- **Run 1 is the first run on GitHub of a change with source lines
  checked by a telltale from the cache.** Its time is not judged: the
  checks build and test this project once for each small change.
- **Whether the slow checks are the runner or the tool** is not found
  out in this step.

## Added after a review of the code, before any run on GitHub

Nothing above is changed. A review of the code on 2026-12-11 made five
findings. They change what this step builds in two ways, and how Q2 and
Q3 are checked.

- **A backtick with a combining mark after it.** `Receipt.code` counted
  backticks by Swift character, and such a backtick is one character
  that is not "`". Markdown still reads it as a backtick, so a fence of
  one ended at it, and what followed could be read as Markdown. Main
  does this too, for a reason of any length. The step now counts them by
  Unicode scalar. This changes `Receipt.code` for every text it quotes,
  which "What is to be built" does not name: for a text with no such
  backtick, nothing changes.
- **A reason's spaces.** Kept whole, a reason kept spaces in a row and at
  its ends, which `quoted` takes out. It now has them as `quoted` leaves
  them, so that a reason reads the same cut or not.
- **Q2's runner could pass a change it should not**: it took "`` ` ` ``"
  for a gap between two spans wherever it was, inside a span too. It now
  reads the spans as Markdown does.
- **Q2's runner passed over a file it could not read** without saying
  so. It now lists every JSON file under `experiments/` that it does not
  take, with why.
- **Q3's runner could miss a changed line** that was a copy of a line
  elsewhere in the summary. It now finds changed lines with a diff.
