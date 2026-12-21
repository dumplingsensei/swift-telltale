# Phase 4, step 3: a replay that the owner sorts

Item 3 of Phase 4 in `PLAN.md`: the checks were run on 24 merged pull
requests of three public packages, chosen by a rule, and the owner read
each receipt as that pull request's reviewer would and said what they
would have done with it. The rules are in `ACCEPTANCE.md`, written
before the run, with three addenda written before any row of the sample
was run. The sort is the owner's alone. A model read the same receipts
after the owner had sorted them, and its reading is kept and counted
nowhere ("How the sort was given").

## Result

- **22 of 24 rows have a receipt.** The other 2, both of
  `apple/swift-collections`, did not end in 40 minutes.
- **The owner's answers, over the 24 rows covered:** act 3, lean 3,
  nothing 16, unreadable 0, no receipt 2.
- **Something wrong in the receipt:** yes for 1 of the 22 sorted, no
  for 21, not looked for 0.
- **What decides, end 4:** "act" and "lean" are 6 of 24, under the half
  that end 3 asks for, and "wrong: yes" is 1 of 24, under the quarter
  of end 2. By the rule the report recommends that **no outside project
  is asked yet**, and the largest of the three counts is "nothing", 16
  of 24: the next step is about **which pull requests the checks are
  worth running on**. Whether an outside project is asked is the
  owner's to decide.
- **The expectations of the harness and the run:** Y1 to Y6 and Y9 pass
  (`runs/check.json`), and Y7 and Y8 are the harness's own test, 183 of
  183 (`runs/self-test.txt`). The six that must pass for the rule to be
  applied do.
- All 3 "act" and the 1 "wrong: yes" are in rows that Phase 0's sample
  has, which the tool was built against. Without those 13 rows the
  counts are of 11: act 0, lean 1, nothing 8, no receipt 2.

## What was run

The sample is 24 rows, the 8 most recent merged pull requests of each of
`apple/swift-argument-parser`, `apple/swift-collections` and
`swiftlang/swift-markdown` that the rule takes, in the order of
`sample.json`. One pull request the rule met was left out by the rule's
own test (`left-out.json`). The 9th most recent of each is the pilot,
which is in no count.

Each row was run once, on 2026-12-13, in a new clone: `action/checks.sh`
with the tool as merged (nothing under `Sources/`, `action/`, `.github/`
or `regression/` differs from the commit this branch starts at) and the
mutation tool at the commit the trial pinned, four jobs, a limit of 40
minutes. The rule for a second run of fail-before could be read for the
22 rows with a first output and not for the 2 without a receipt. It
asks for one in 13 of the 22, and there the second output was the same
bytes as the first in 13 of 13. Of 37 starts, 24 of the checks and 13 of the second run, 0 gave
no outcome (`runs/starts.json`), so no row was run again.

The pilot's 3 rows each gave a receipt, in 168, 1,477 and 187 seconds
(`pilot-rows/`). That is its second run. It was first run with the
harness as it was after the first review, before the second review's
findings were put right; those changed the form of the records, so it
was run again with the harness the sample was run with, and that run is
the one kept. This session compared the two runs' outputs of the tool,
the same bytes in 9 of 9 files, but the first run's files are scratch
and not kept, so that cannot be checked from here. Nothing of the
sample, the limits or the configurations was changed for what the pilot
showed.

The rows covered, 24, were named by the owner and committed in
`covered.json` before the first row of the sample was run.

## Each row

From `rows/NN/row.json`, `rows/NN/mutants.json` and `sort.json`. "P0"
marks a row that Phase 0's sample has. "Lines" are the changed lines of
source files, and "comment" those of them that are blank or a comment.
"Listed" are the small changes the receipt lists, of which a test
caught some, none noticed some ("unnot.") and some could not be
determined ("n.d."). "Named" is the number of tests fail-before names.

| Row | Package | Pull request | P0 | Seconds | Lines | Comment | Listed | Caught | Unnot. | N.d. | Fail-before | Named | Receipt's lines | Do | Wrong |
| ---: | --- | ---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- | --- |
| 1 | swift-argument-parser | 977 | P0 | 125 | 56 | 20 | 11 | 10 | 1 | 0 | does not build without it | 0 | 40 | nothing | no |
| 2 | swift-collections | 871 | | 1,782 | 4 | 3 | 1 | 1 | 0 | 0 | tests notice | 2 | 34 | nothing | no |
| 3 | swift-markdown | 298 | P0 | 138 | 4 | 1 | 1 | 1 | 0 | 0 | tests notice | 1 | 33 | nothing | no |
| 4 | swift-argument-parser | 966 | P0 | 91 | 7 | 0 | 0 | 0 | 0 | 0 | tests notice | 3 | 23 | lean | no |
| 5 | swift-collections | 905 | | 2,400 | | | | | | | | | | no receipt | |
| 6 | swift-markdown | 259 | P0 | 136 | 2 | 0 | 4 | 2 | 2 | 0 | tests notice | 3 | 43 | act | no |
| 7 | swift-argument-parser | 970 | P0 | 87 | 1 | 0 | 0 | 0 | 0 | 0 | tests notice | 1 | 21 | nothing | no |
| 8 | swift-collections | 894 | | 984 | 3 | 2 | 0 | 0 | 0 | 0 | tests notice | 1 | 21 | nothing | no |
| 9 | swift-markdown | 280 | P0 | 125 | 3 | 0 | 1 | 1 | 0 | 0 | tests notice | 1 | 33 | nothing | no |
| 10 | swift-argument-parser | 964 | P0 | 92 | 32 | 7 | 4 | 2 | 2 | 0 | not determinable | 0 | 38 | nothing | no |
| 11 | swift-collections | 891 | | 2,400 | | | | | | | | | | no receipt | |
| 12 | swift-markdown | 278 | | 99 | 1 | 0 | 0 | 0 | 0 | 0 | no test notices | 0 | 17 | nothing | no |
| 13 | swift-argument-parser | 961 | P0 | 120 | 8 | 4 | 4 | 4 | 0 | 0 | tests notice | 2 | 34 | lean | no |
| 14 | swift-collections | 859 | | 993 | 34 | 34 | 0 | 0 | 0 | 0 | no test notices | 0 | 17 | nothing | no |
| 15 | swift-markdown | 276 | P0 | 268 | 252 | 44 | 52 | 33 | 17 | 2 | tests notice | 2 | 81 | act | yes |
| 16 | swift-argument-parser | 968 | | 84 | 1 | 1 | 0 | 0 | 0 | 0 | no test notices | 0 | 17 | nothing | no |
| 17 | swift-collections | 906 | | 1,012 | 40 | 40 | 0 | 0 | 0 | 0 | no test notices | 0 | 17 | nothing | no |
| 18 | swift-markdown | 274 | P0 | 130 | 12 | 1 | 1 | 1 | 0 | 0 | tests notice | 1 | 33 | nothing | no |
| 19 | swift-argument-parser | 949 | P0 | 214 | 167 | 37 | 21 | 8 | 12 | 1 | not determinable | 0 | 68 | act | no |
| 20 | swift-collections | 903 | | 897 | 1 | 0 | 0 | 0 | 0 | 0 | no test notices | 0 | 18 | nothing | no |
| 21 | swift-markdown | 272 | P0 | 123 | 1 | 0 | 1 | 1 | 0 | 0 | tests notice | 1 | 33 | nothing | no |
| 22 | swift-argument-parser | 933 | | 136 | 7 | 7 | 0 | 0 | 0 | 0 | no test notices | 0 | 17 | nothing | no |
| 23 | swift-collections | 896 | | 904 | 3 | 0 | 0 | 0 | 0 | 0 | tests notice | 1 | 21 | lean | no |
| 24 | swift-markdown | 250 | P0 | 123 | 1 | 0 | 1 | 1 | 0 | 0 | tests notice | 2 | 34 | nothing | no |

In row 5 the script's last line says that `telltale mutants` had ended,
after 2,175 seconds, and fail-before had not ended when the limit came.
In row 11 `telltale mutants` had not ended. Row 5 made no receipt, so
its line is empty and it is in no sum of the receipts' counts below,
but its `mutants.json` is kept: 10 changed lines, 1 of them blank or a
comment, and 6 small changes listed, of which a test caught 2, none
noticed 3 and 1 was not reached.

## The owner's answers

From `decision.json`, which the harness counts from `sort.json` and
`covered.json`. The owner's note for each row is in `sort.json`.

| | act | lean | nothing | unreadable | no receipt | wrong: yes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All rows covered | 3 of 24 | 3 of 24 | 16 of 24 | 0 of 24 | 2 of 24 | 1 of 24 |
| `apple/swift-argument-parser` | 1 of 8 | 2 of 8 | 5 of 8 | 0 of 8 | 0 of 8 | 0 of 8 |
| `apple/swift-collections` | 0 of 8 | 1 of 8 | 5 of 8 | 0 of 8 | 2 of 8 | 0 of 8 |
| `swiftlang/swift-markdown` | 2 of 8 | 0 of 8 | 6 of 8 | 0 of 8 | 0 of 8 | 1 of 8 |
| Without the rows Phase 0's sample has | 0 of 11 | 1 of 11 | 8 of 11 | 0 of 11 | 2 of 11 | 0 of 11 |

Of the 11 rows that Phase 0's sample does not have, 8 are of
`apple/swift-collections`, so that last line says little apart from
that package's.

The three rows with "act", in the owner's words:

- **Row 6**, pull request 259 of `swiftlang/swift-markdown`: line 267,
  `> 1` changed to `>=` or to `!=`, fails no test either way, and the
  line is run. The owner would ask whether one backtick with symbol
  links turned on is tested.
- **Row 15**, pull request 276 of `swiftlang/swift-markdown`: the
  `deinitialize` on lines 177 and 189 can be removed and no test fails,
  in a pull request that is about the stack when child nodes are
  released.
- **Row 19**, pull request 949 of `apple/swift-argument-parser`: on
  line 199 the snapshot comparison can be removed and no test fails,
  and the same holds on line 155 with the comparison of the exit code
  changed to `true`.

### Counted after the sort

These follow from the table above and from no rule written beforehand.
They are here because the rule's end points at which pull requests the
checks are worth running on.

- **A change that no test noticed.** 5 of the 22 receipts list at least
  one: act 3, nothing 2. The other 17 list none: act 0, lean 3, nothing
  14.
- **No small change listed at all.** 10 of 22 receipts: lean 2, nothing
  8. In 4 of those 10 every changed line of a source file is blank or
  a comment (rows 14, 16, 17 and 22); row 14 also changes 23 lines of a
  test file, and the other three change nothing else. Two of the four
  took 993 and 1,012 seconds. The 10 rows took 5,288 seconds together.
- **Changes listed and every one caught.** 7 of 22 receipts: lean 1,
  nothing 6.
- **The size of the change.** 16 of 22 receipts are of a change of 12
  lines or fewer: act 1, lean 3, nothing 12. In the notes of rows 1, 2
  and 18 the owner says the change would be read in full in any case.

## What is counted by rule

From `tallies.json`, of all 24 rows.

- **Receipts:** 22 of 24. No receipt: 2 of 24, both at the limit, none
  by the script's status.
- **Fail-before**, of the 22 rows with its output: tests notice 13, no
  test notices 6, not determinable 2, does not build without it 1. It
  names 21 tests in all, in 13 rows. It gives a reason with "not
  determinable" alone, and the same one in both rows, 10 and 19: the
  change touches a file that is no test target's and imports a testing
  library, as test code does, so with it undone the two runs would not
  be known to be of the same tests.
- **With each line changed**, summed over the 22 rows: 640 lines
  changed, 75 of them with a small change listed, 102 changes listed,
  of which a test caught 65, none noticed 34 and 3 were not
  determinable.
- **Seconds:** 13,465 for the 24 scripts, 11,373 of them for the 8 rows
  of `apple/swift-collections`, 949 for `apple/swift-argument-parser`
  and 1,142 for `swiftlang/swift-markdown`. The longest is 2,400, the
  limit. Of the two checks, `telltale mutants` took 5,662 in the 23
  rows where it ended and fail-before 5,177 in the 22 where it did;
  making the receipt took 0.2 in all.
- **More than 446 seconds:** 8 of 24, which are 8 of 8 rows of
  `apple/swift-collections` and none of the other 16. That is the time
  beyond which a row might not end in a job's time on a runner, by step
  7 of Phase 3's largest ratio.
- **The receipt's lines:** 693 in 22 receipts, the longest 81. Over 50
  lines, step 7's bound for one screen: 2 of 22 (rows 15 and 19).
- **Fail-before twice:** ran in 13 of the 22 rows with a first output,
  the same bytes in 13 of 13.
- **Phase 0's category beside fail-before's verdict**, for the 13 rows
  Phase 0's sample has: where Phase 0 had A or A2 (10 rows) fail-before
  says tests notice in 10 of 10; where it had C (3 rows), fail-before
  says does not build without it in 1 and not determinable in 2. A
  table and not an expectation, as `ACCEPTANCE.md` says.

Without the rows Phase 0's sample has, 11 rows: 9 with a receipt and 2
without, at the limit. Fail-before says no test notices in 6 of 9 and
tests notice in 3 of 9, and names 4 tests, in 3 rows. Over the 9, 94
lines changed and 1 small change is listed, which was caught. Seconds:
11,693 for the 11 scripts, `telltale mutants` 4,710 in 10 rows and
fail-before 4,357 in 9. More than 446 seconds: 8 of 11. The receipt's
lines: 179 in 9 receipts, the longest 34, none over 50. Fail-before
twice: 3 rows, the same bytes in 3 of 3.

## What the owner found wrong

Row 15, lines 178 and 190 of `Sources/Markdown/Base/RawMarkup.swift`:
the receipt gives the line's text as `}` and says under it that what was
removed is `withUnsafeMutablePointerToElements { ...`.

`rows/15/mutants.json` shows why. The mutation removes a call that
spans several lines, and the change is filed under the call's last
line, whose text is the closing brace. The same holds in row 19, at
lines 151 and 199 of
`Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting.swift`,
where the last line of the call reads `sourceLocation:
sourceLocation)`, and at lines 189 and 191, in a block no test enters.
So the receipts show it at 6 lines in 2 receipts: 4 where no test
noticed the removal and 2 where it was not reached. A seventh, line 199
of the file in row 15, was caught, and a receipt does not list those.
The owner's answer for row 19 is "no". Asked about it
once the answers were in, the owner left both as given, so the count is
1 of 24 and not 2. Either count is under the quarter. Whether the line
comes from the mutation tool's record or from how the tool reads it was
not looked into.

## How the sort was given

Said in full, since the rule rests on whose answers these are.

- The owner sorted the 22 receipts from `sheet.md` and gave the answers
  on 2026-12-21, eight days after the run. Before then this session
  said nothing of what a receipt shows: the counts of rows with and
  without a receipt, the times and the expectations' verdicts only.
- The owner then gave the answers to a language model, which is not
  this session, and it made a reading of its own and set the two side
  by side. The owner passed both tables to this session. That the
  owner's answers came first is as the owner says; nothing kept here
  shows the order.
- In the owner's message the two tables stood under each other's
  labels: the model's remarks called "yours" the table the message
  called the model's. This session asked twice. The owner named the
  answer they had given for row 10, "nothing", which settles it: the
  table with "act" for rows 6, 15 and 19 is the owner's, and it is what
  `sort.json` holds.
- The model's table is kept in `model-reading.md` and is counted
  nowhere. Its first answer is the owner's for 18 of 22 receipts and
  its second for 21 of 22, and counted as the rule counts it reaches
  the same end. It read files the sheet does not give the owner.
- The notes in `sort.json` are the owner's, put into English by this
  session. The note for row 19 came with its last sentence cut off, and
  at the owner's word that sentence is left out.
- When it asked which table was whose, this session also told the
  owner that both reach the same end, and that rows 15 and 19 share a
  cause. No answer was changed afterwards.

## The reviews from outside

The rules and the harness were reviewed before any row was run
(`runs/review.txt` has every point).

- **The first review was ended by the reviewing service** at its usage
  limit before it wrote its findings. No other reviewer was put in its
  place. What it had tried by then gave 18 points: 4 on the rules,
  answered in Addendum 2, and all 18 put right in the harness.
- **The second review ended**, with 6 findings on the rules, answered
  in Addendum 3, and 13 on the harness, all put right. The ones that
  bear most on the result: the rows covered could be chosen with the
  sheet in view, so they are named before the run; nothing said what
  must hold for the rule to be applied, so six expectations must pass;
  and the harness could count from rows that did not hold together.

- **A third review read this report**, with the sort, the counts made
  from it and the changes to the plan, before they were pushed. It
  recomputed every count and found the table of rows, the owner's
  counts, the end reached and the counts made after the sort as the
  files give them, and nothing private. Its nine findings are on what
  the report said beside the counts, and each is put right here: what
  `tally` and `check` need, how many lines the removal is shown under,
  the counts by rule that were missing, what is kept of the pilot's
  first run, a change called one of comments alone that also adds a
  test, what fail-before undoes, what row 5 kept, a time read as a
  limit in the plan, and how the model's reading is named at the top.

The harness's changes made after the second review were not reviewed:
the commit that puts its findings right, and one that lets the privacy
scan through the tool's own placeholder for its work folder.

## What decides

The six expectations hold, so the rule is applied, over the 24 rows
covered.

1. Fewer than 12 rows covered: no, 24, and every row with a receipt is
   sorted.
2. "Wrong: yes" for a quarter or more: no, 1 of 24, where a quarter is
   6. All 22 receipts were looked at for this.
3. "Act" and "lean" together half or more: no, 6 of 24, where half is
   12.
4. **Otherwise: no outside project is asked yet.** Of the three counts,
   "nothing" is 16, "no receipt" 2 and "unreadable" 0, so the next step
   is about which pull requests the checks are worth running on.

The quarter and the half are this session's choice and follow from
nothing measured (`ACCEPTANCE.md`). The result is not near either.

## Put to the owner

1. **Whether an outside project is asked.** The rule says not yet. It
   is the owner's to decide.
2. **Which pull requests the checks are worth running on.** What the
   sort shows, with the counts above: the owner acted only where a
   receipt listed a change that no test noticed, 3 of 5 such receipts
   and 0 of the other 17. A receipt that lists no small change at all
   was "nothing" in 8 of 10, and in 4 of those 10 no changed line of
   a source file is code. A next step could have the tool say early, and cheaply, that
   a change holds nothing for it to judge, or have the receipt lead
   with the lines no test noticed and say little else. Which, if
   either, is a step to plan.
3. **The time on a large package.** Both rows without a receipt and
   every row over 446 seconds are of `apple/swift-collections`, where a
   change of one line took 897 seconds and one of four lines 1,782 on
   this machine. A runner took 2.2 to 5.4 times as long in step 7 of
   Phase 3, so at the larger ratio none of its 8 rows would end in a
   job's time there. This joins the point left open in step 2, that a
   job that runs out of time keeps nothing.
4. **The removal of a call of several lines is shown under its last
   line** (above). Seen at 6 lines in 2 receipts.
5. **What fail-before's verdict covers.** It undoes together every
   file it undoes: the changed files of the package's targets that are
   not tests, and not the tests or a file that is no target's, which
   the receipt says. In row 23 that is one file, with one assignment
   added in each of three branches, and one test fails without them:
   that shows the three together are noticed, and not each of them. The
   receipt does not say that. The model's remarks raised it (`model-reading.md`); it is
   true of the tool as built.
6. From step 2, unchanged: a test that fails by chance is named as
   noticing the change (here the second run of fail-before differed in
   0 of 13 rows); a job that succeeds keeps no log of the checks; and
   the four points carried from that step's `ACCEPTANCE.md`.

## What this step does not show

As `ACCEPTANCE.md` said beforehand: one reader, who built the tool and
maintains none of the three packages, reading each pull request after
it was merged; three carefully tested libraries; runs on this machine
and not on a runner; one configuration for `apple/swift-collections`.

And from the run:

- 13 of the 24 rows are pull requests the tool was built against, and
  every "act" is among them. The 11 others are 8 of one package and 3
  more, and 2 of those 8 have no receipt.
- The two rows without a receipt were not sorted, by the rule. What
  their receipts would have been worth is not known.
- The owner saw a model's reading of the same receipts after sorting.
  The answers are the owner's; a second sort by another person was not
  made.

## Nothing private (Y5)

Every file this step keeps was scanned by the harness, which refuses to
keep one that holds an absolute path, an address of e-mail, the host's
name or a token; the one form let through is the tool's own placeholder
`<work>/` for its work folder. A second scan by hand of everything kept
found the same and nothing else. The sheet and the sample hold no title
of a pull request and no name of its author, and the model's reading is
kept without saying which model it was.

## How to run it again

```sh
python3 experiments/phase4-step3/replay.py self-test
python3 experiments/phase4-step3/replay.py sample --check
python3 experiments/phase4-step3/replay.py tally    # decision.json from sort.json
python3 experiments/phase4-step3/replay.py check    # runs/check.json
```

`tally` and `check` read the kept files and need no network and no
build. Both apply the sample's rule again, which reads the clones of
the three packages under `.work/repos/`: without them Y1 is unknown, so
`tally` gives the counts and no end, and `check` ends with 1. The rows themselves are not to be run again: a row that
has an outcome is never run again, and `keep` refuses to change a kept
row. `replay.py`'s docstring says how a row was run, with which
arguments, and what each file under `rows/` is.
