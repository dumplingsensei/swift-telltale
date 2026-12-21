# Phase 4, step 4: less where there is nothing to judge, and where the time goes

Written on 2026-12-22, before any code of the tool is changed and before
the measurement below is run. It is a proposal: the owner has not yet
said which parts are built. If an expectation turns out to be wrong, the
report says so. It is not changed here after the fact.

## Why

Step 3's rule ended at "no outside project is asked yet", and "nothing"
was the largest count, 16 of 24, so this step is about which pull
requests the checks are worth running on. Two rows had no receipt, both
of `apple/swift-collections`, where every row took 15 minutes or more.
And the owner found one thing wrong, in the way a removed call of
several lines is shown.

What this step cannot show: that a reviewer acts more often. Neither
half of part A turns a "nothing" into an "act". The first makes a
receipt with nothing in it cheap, and the second makes one with
something in it quick to read. Whether the checks are worth their time
to a reviewer needs a second sort, of pull requests the tool was not
built against, which is a later step and the owner's to ask for.

## What was looked at before writing this

From the kept rows and the clones, with no build and no row run again.

- **The filter.** Of the 24 rows, the changed files a check would look
  at differ in blank and comment lines alone, on both sides of the diff,
  in 4: rows 14, 16, 17 and 22. The owner's answer was "nothing" to 4 of
  4. In row 16 the file also holds `"""`, inside which a line that
  starts with `//` is text and not a comment.
- **Nothing listed.** 10 of 22 receipts list no small change, those 4
  among them. In each, `telltale mutants` built the project and ran all
  its tests before it asked the mutation tool what there was to change.
  In 2 of those 10 (rows 4 and 23) the owner answered "lean", for what
  fail-before said: so a check that has nothing to judge is left out,
  and not the pull request.
- **The seconds this would have saved.** Rows 14, 17 and 22 whole, 2,142
  seconds, and `telltale mutants` in rows 4, 7, 8, 12, 16, 20 and 23,
  916 seconds: at most 3,058 of 13,465 (23%), before what the listing
  itself takes. Neither row without a receipt is among them.
- **Whole runs of the tests.** `telltale mutants` runs all the tests
  once if nothing is listed, and 3 + n times for n changes listed: its
  own first run, the mutation tool's first run, a run the tool times,
  and one for each change. At about 240 seconds a run that gives 265
  seconds for none, 1,010 for one and 2,210 for six, builds counted. The
  rows took 255 to 288, 1,068 and 2,175. So the number of whole runs
  explains the time, and what is not known is what makes one run take
  240 to 330 seconds and what would make it shorter.
- **The removed call.** The mutation tool's record holds where the call
  ends and its text with the line ends taken out. Read backwards from
  that end in the file, leaving out white space, the text matches
  exactly for 29 of the 29 removals in the kept rows, and 7 of them
  start on an earlier line: the 7 the report of step 3 counts.

## Part A: which pull requests, and what the receipt says first

Of the two ways the report of step 3 names, both are built, each small.
The filter alone leaves the 5 receipts with an unnoticed change as they
are, with the finding 32 to 37 lines down. The receipt alone leaves 17
minutes spent on a change of comments.

**A1. A change of comments alone ends early.** Both checks end without
a build when each file they would look at was changed, not added,
removed or renamed, is a Swift file, and every line the change added to
it *and every line it took away* is blank or starts with `//`. A file
that holds `"""`, `/*`, `#/` or `#sourceLocation` on either side is
never such a file, since there a line that looks like a comment may not
be one: the checks then run as before. The output says that nothing was
built and why. It never says that a test passes.

This turns round S5 of step 3 of Phase 3, which had such a change built
and tested, and the case `p3-comment-only` that holds it.

**A2. The mutation tool is asked for its list first.** If it lists
nothing on a changed line, `telltale mutants` ends there, with no build
and no run of the tests. One thing is lost: a project whose own tests
fail is no longer found out by this check when there is nothing to
change. The output says that the tests were not run.

**A3. The receipt leads with what no test noticed.** After the title,
before everything else, one of these, in words the owner is to settle:

- *some unnoticed*: "**No test noticed 2 of the 4 small changes tried,
  on 1 of the 2 changed lines:**" and the list that today stands last,
  with its closing sentences;
- *some tried, none unnoticed*: "**4 small changes were tried, on 2 of
  the 3 changed lines, and a test caught each.** Nothing is said of the
  other line.", or how many are not determinable;
- *none tried*: "**No small change was tried on any of the 3 changed
  lines, so nothing is said of them here.**";
- *nothing judged, or not run*: the reason, as now.

Then fail-before's section, then the counts. The tables are left out
when nothing was tried. Every count keeps its denominator. A comment is
still posted when there is nothing to judge: silence would read as pass.

**Files.** `MutantsRun.swift` (the early end, the order of the list and
the first run), `FailBefore.swift` (`plan()` and its early end),
`Git.swift` (the lines a diff takes away, which it does not keep today),
`Compose.swift`, `Receipt.swift` (`markdown()` alone), `Report.swift`.
`action/` is not changed for this part. In `regression/`:
`p3-comment-only` changes in all three parts, the 10 kept `receipt.md`
change, and new cases are added for what must *not* end early.

**Expectations.**

- **Z1.** By git alone, over the 24 rows: rows 14, 17 and 22 are changes
  of comments alone, and 0 of the other 21 is, row 16 among them.
- **Z2.** New cases of the set, each built as before, n of n: a comment
  added where code was taken away; a `//` line inside `"""`; inside
  `/* */`; a comment beside a changed resource; a renamed file.
- **Z3.** For a change of comments alone, and for one with nothing
  listed, no build and no run of the tests is started by the check that
  has nothing to judge, seen from the commands it starts and not from
  what it prints.
- **Z4.** The receipts of the 22 rows made again from the kept outputs,
  into a scratch folder: in 5 of 5 with an unnoticed change, the first
  such line of source is within the first 10 lines; 0 of 22 is longer
  than it was; and `receipt.json`, `receipt.sarif` and the annotations
  are the same bytes in 22 of 22.
- **Z5.** No sentence of a receipt that tried nothing says or implies
  that a test passed or that the change is covered. The owner reads the
  four forms before they are merged.

## Part B: where the time goes on a large package

`profile.py`, beside this file, on another machine than the owner's. It
changes nothing of the tool, and writes only under the folder it is
given. It runs none of the replay's rows: it takes
`apple/swift-collections` at c33ed4eb, which is the merge commit of no
row and not of the pilot, and changes made up for the purpose on top.

**Stages**, in this order, each kept as soon as it ends:

1. `facts`: chip, cores, memory, toolchain, commits.
2. `builds`: from an empty folder: plain, with coverage, and in release.
3. `suite`: all the tests, already built, by each of: `serial`, as
   `telltale mutants` and the mutation tool run them; `workers1`, as
   fail-before does; `workers4`; each of these three twice, in the order
   s 1 4 4 1 s; then `coverage` and `release` once each. From the report
   files, the seconds of each test and of each test target.
4. `target`: the tests of `TrailingElementsTests` alone.
5. `listing`: the mutation tool's list for a change with nothing to
   change and for one with one change listed.
6. `tool-one`: `telltale mutants` as it is, on the change with one small
   change, with each `swift` and `git` it starts timed from outside, and
   the mutation tool's own record of its times.
7. `tool-workers`: three small changes, the mutation tool by itself with
   `--workers 1` and `--workers 4`.

A command that fails, or is stopped by its limit, or is not started
because the budget of minutes is used up, is written down as that, and
what needs it is unknown. Not measured beforehand: how long the whole
takes. By the seconds the replay kept, about an hour and a half on that
machine; a runner was 2.2 to 5.4 times slower.

**The ideas, and what each is judged by.** The time of both checks is
put together from the measured parts for a change with 0, 1 and 6 small
changes listed:

    fail-before = 2 x (plain build + workers1)
    mutants     = coverage build + coverage run
                  + (if n > 0) plain build + (2 + n) x serial

| Idea | Measured by |
|---|---|
| I1 list first (A2) | `listing` against the first run |
| I2 no coverage until a change survives | `coverage` against `serial` |
| I3 four test processes in fail-before | `workers4` against `workers1` |
| I4 four workers in the mutation tool | `tool-workers` |
| I5 the package's tests in release, by configuration alone | `release` against `serial` |
| I6 first the test targets that can reach the change | `target`, and the seconds by target |
| I7 one first run for both checks | the model alone |

`model()` in `profile.py` has the arithmetic of each, written before the
run. Three of them are estimates, and are reported as that: the mutation
tool uses no more workers than there are changes, so I4's ratio is of
three at a time and is taken to hold for six; I5's is measured on
`serial` and is taken to hold for the other ways; and I2 leaves out the
one run with coverage that a change no test noticed would still need.

**What decides**, for each idea:

1. It takes a quarter or more off the time of both checks for a change
   with 0, 1 or 6 listed. For I1 to I7 the same arithmetic, in
   `profile.py`, before it is run.
2. Where it runs the same tests in another way (I2 to I5), each test has
   the same outcome by name as in the way it replaces, and for I4 each
   small change has the same verdict. The package turns on randomised
   tests, so if two runs *of one way* differ, this is unknown, and not
   failed. I7 would run the tests in a way this does not measure, with
   coverage and as fail-before runs them, so for it this is unknown.
3. It undoes no rule in `PLAN.md` and no earlier decision.

All three: it is built in this step. 1 and 2 but not 3: it is put to the
owner with the numbers. Not 1, or 2 unknown or failed: it is not built,
and the report says so. The quarter is this session's choice and follows
from nothing measured.

Known beforehand under 3: I3 goes against the reason fail-before runs
one test at a time (step 6 of Phase 1), so at most it becomes something
a project asks for in its configuration. I6 can never decide alone. The
tests of `apple/swift-argument-parser` start programs the package
builds, and `ArgumentParserExampleTests` does not declare that it
depends on them, so "no test target that depends on it" is not "no test
that runs it". A test that fails in a smaller run is still a test that
fails, so I6 may be a first pass, and what survives it needs all tests.

If, with every idea that passes, a change with 6 listed still takes more
than 35 minutes in the model, the report says that both checks do not
fit a job for this package, and the advice for one like it is
`"checks": ["fail-before"]`. Seconds are of the machine that ran it, and
neither the owner's nor a runner's; the shares are what is compared.

- **Z6.** Every stage has an outcome, 7 of 7, and the model's time for
  one small change is within a quarter of what `tool-one` took. If it is
  not, the model is wrong, and no idea is judged by it.

## Part C: the small ones, in order

1. **A job that runs out of time keeps nothing**, and 2 of 24 rows had
   no receipt for that. Built whatever part B shows: fail-before runs
   first, since its time is bounded and the other's is not;
   `telltale mutants` takes a limit for the whole of its run, and at the
   limit gives its output with the reason, as it does today when the
   mutation tool runs over; and `checks.sh` gives it what is left of a
   time the configuration names, 35 minutes without one.
   **Z7:** with a limit it cannot meet, on a small made package,
   `checks.sh` ends with 0, and the receipt has fail-before's answer and
   the reason under the other heading, with no count of caught changes.
2. **A job that succeeds keeps its log.** The logs are uploaded always,
   as the receipt is. **Z8:** the step's own pull request shows it.
3. **A removed call of several lines** is shown with the line it starts
   on: "lines 167 to 178", and the first line's text. The start is found
   as above, and only by an exact match; without one the line is shown
   as now. `mutants.json` gains a field for such a change alone, and
   which lines count as changed stays as it is. **Z9:** 29 of 29 matched
   and 7 of 29 with an earlier start on the kept rows; a new case of the
   set; no other expected file of `mutants` changes.
4. **What fail-before's verdict covers.** One sentence after the count
   of files, when tests fail without the change: "They were undone
   together, so this is of the change as a whole, and not of each file
   or line." In the same change as A3, so that the receipts are recorded
   again once.
5. **A test that fails by chance is named as noticing.** Next, and not
   in this step: it is the only one here that can make the tool say
   something untrue, so it gets its own rules first. It was seen once on
   a runner, and in 0 of 13 second runs of the replay. The likely form:
   the tests named, and only they, are run again without the change, and
   one that then passes is listed apart, as not the same twice.

Left, with the reason: "Not run." for a check not asked for, which needs
the receipt to be told of the configuration; a fork's pull request under
one check, which is a change to the workflow with rights to write, and a
step of its own; the caches' workflow making the mutation tool's for a
repository that never asks; and a trial on GitHub of the form another
repository calls, which is the owner's to ask for.

**Z10.** Nothing else changes: the whole set of `regression/`, run at
the commit this step starts from on the machine it will be run on, and
again after each change below. Every case that no part above names is as
expected. A case the first run finds different there is the machine's,
and is named before any code is changed.

**Z11.** Nothing private in what the step keeps.

## Order

Each is a branch and a pull request of its own, with one review from
outside, and the set run on the other machine before it is merged.

1. The set at the starting commit, and `profile.py`, on that machine.
2. A1 and A2.
3. A3 and C4: the owner settles the words first.
4. C1 and C2.
5. C3.
6. Those of I2 to I7 that the rule lets through, if any.

Then the report. After it, C5 and a second sort are the two candidates
for what comes next.
