# Phase 4, step 4: less where there is nothing to judge, and where the time goes

Written on 2026-12-22, before any code of the tool is changed and before
the measurement below is run. It is a proposal: the owner has not yet
said which parts are built. If an expectation turns out to be wrong, the
report says so. It is not changed here after the fact.

A review from outside read the first form of this file and of
`profile.py`, and made 17 findings before anything was built or run.
This is the form after them. What they changed most: what an early end
loses is named and put to the owner, a limit covers both checks and not
one, and the measurement decides on two ideas and only reports on the
others.

## Why

Step 3's rule ended at "no outside project is asked yet", and "nothing"
was the largest count, 16 of 24, so this step is about which pull
requests the checks are worth running on. Two rows had no receipt, both
of `apple/swift-collections`, where every row took about 15 minutes or
more. And the owner found one thing wrong, in the way a removed call of
several lines is shown.

What this step cannot show: that a reviewer acts more often. Neither
half of part A turns a "nothing" into an "act". The first makes a
receipt with nothing in it cheap, and the second makes one with
something in it quick to read. Whether the checks are worth their time
to a reviewer needs a second sort, of pull requests the tool was not
built against, which is a later step and the owner's to ask for.

## What was looked at before writing this

From the kept rows and the clones, with no build and no row run again.

- **The filter.** Of the 24 rows, the source files differ in blank and
  comment lines alone, on both sides of the diff, in 4: rows 14, 16, 17
  and 22. The owner's answer was "nothing" to 4 of 4. In row 16 the file
  also holds `"""`, inside which a line that starts with `//` is text
  and not a comment.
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
  once if nothing is listed, and about 3 + n times if n changes are
  tried: its own first run, the mutation tool's first run, a run the
  tool times, and one for each change, those on lines that did not
  change included. At about 240 seconds a run that gives 265 seconds for
  none, 1,010 for one and 2,210 for six, builds counted. The rows with
  none took 256 to 288, the one with one 1,068 and the one with six
  2,175. Fail-before is two builds and two runs: they are 98% of its
  seconds or more in 6 of 6 rows of that package. So the number of whole
  runs explains the time, and what is not known is what makes one run
  take 240 to 330 seconds and what would make it shorter.
- **The removed call.** The mutation tool's record holds where the call
  ends, and its text with the line ends taken out. Read backwards from
  that end in the file, leaving out white space, the text matches
  exactly for 29 of the 29 removals in the kept rows. In 8 the matched
  text begins on an earlier line. In one of the 8, row 2, that is a
  comment above the call, and the call is on one line. The other 7 are
  the 7 the report of step 3 counts.

## Part A: which pull requests, and what the receipt says first

Of the two ways the report of step 3 names, both are built, each small.
The filter alone leaves the 5 receipts with an unnoticed change as they
are, with the first such line of source on their line 33 to 40. The
receipt alone leaves 17 minutes spent on a change of comments.

**A1. A change of comments alone ends early.** Both checks end without
a build when every file they would look at is one of which all this
holds, and otherwise run as before:

- it was changed, and not added, removed or renamed;
- the package's description names it among the sources of a target that
  is no test target, and not among any target's resources;
- every line the change added to it *and every line it took away* is
  blank or starts with `//`;
- on neither side does it hold `"""`, `/*`, `#/`, `#line`, `#column`,
  `#sourceLocation`, or a carriage return with no line feed after it.

The output says that every changed line of a source file is blank or a
comment, so nothing was built and no test was run. It is an unmeasured
change, and never one that passed.

*What is lost, for the owner to accept or not:* what fail-before can say
where a test depends on a source's text or on where its lines stand,
with none of the marks above in the file: a test that reads the source,
a macro that reads its comments, or a function elsewhere that takes the
line it is called from. A rule on text cannot rule these out. If that is
not accepted, fail-before runs as before for such a change, and only
`telltale mutants`, which has nothing to change in a comment, ends
early.

This turns round S5 of step 3 of Phase 3, which had such a change built
and tested, and the case `p3-comment-only` that holds it.

**A2. The mutation tool is asked for its list first.** If its first
list, with no line left out, holds nothing on a changed line, `telltale
mutants` ends there, with no build and no run of the tests. A list that
fails or cannot be read is a reason for "nothing was judged", as now,
and never an empty list. An empty list after a build failed and lines
were left out is another case, and keeps what the failed builds showed.
What is lost: that the project's own tests fail, run out of time, are
none, or leave a log that cannot be read is no longer found out by this
check when there is nothing to change. The output says that the tests
were not run.

**A3. The receipt leads with what no test noticed.** After the title,
before everything else, one of these, in words the owner is to settle.
The count is of changes listed on changed lines, as the receipt has it
today:

- *some unnoticed*: "**No test noticed 2 of the 4 small changes listed,
  on 1 of the 2 changed lines:**" and the list that today stands last,
  with its closing sentences, and how many are not determinable, if any;
- *some listed, none unnoticed*: "**A test caught 4 of the 4 small
  changes listed, on 2 of the 3 changed lines.** Nothing is said of the
  other line.", and how many are not determinable, if any;
- *listed, and none could be determined*: that, and no other count, as
  L2 of step 8 of Phase 3 has it;
- *none listed*: "**No small change was listed on any of the 3 changed
  lines, so nothing is said here of whether a test would notice one.**";
- *nothing judged, or not run*: the reason, as now.

Then fail-before's section, then the counts and tables, which are left
out where they are today. A comment is still posted when there is
nothing to judge: silence would read as pass.

**Files.** `MutantsRun.swift` (the early end, and the first list before
the first run), `FailBefore.swift` (`plan()` and its early end),
`Git.swift` (the lines a diff takes away, which it does not keep today),
`Compose.swift`, `Report.swift`, and `Receipt.swift` (`markdown()`
alone), with their tests in `Tests/`, of which `ReceiptTests.swift`
holds the receipt's words. `action/` is not changed for this part. In
`regression/`: `p3-comment-only` changes in all three parts, the 10 kept
`receipt.md` change, and the cases of Z2 are new.

**Expectations.**

- **Z1.** By git and the package's description alone, over the 24 rows:
  rows 14, 17 and 22 are changes of comments alone, and 0 of the other
  21 is, row 16 among them.
- **Z2.** New cases that must not be taken for comments alone, each
  judged for each of the two filters apart, n of n: a comment added
  where code was taken away; a `//` line inside `"""`; one inside
  `/* */`; a comment above a `#line`; a comment beside a changed
  resource; a Swift file that is itself a resource; a bare carriage
  return after a `//`; a renamed file. And for A2: a list that fails; a
  plan that cannot be read; a plan with changes on unchanged lines
  alone; an empty list after lines were left out.
- **Z3.** For a change of comments alone, and for one with nothing
  listed, no build and no run of the tests is started by the check that
  has nothing to judge, seen from the commands it starts and not from
  what it prints.
- **Z4.** With A3 and before C3: the receipts of the 22 rows made again
  from the kept outputs, into a scratch folder. In 5 of 5 with an
  unnoticed change, the first such line of source is within the first 10
  lines; 0 of 22 is longer than it was; and `receipt.json`,
  `receipt.sarif` and the annotations are the same bytes in 22 of 22.
- **Z5.** Where no small change was listed, or the check was not run, no
  sentence of that check's part says or implies that a test passed or
  that the change is covered. Fail-before's own result stands beside it
  unchanged. Cases: each of the five forms above, with fail-before
  noticing and not run. The owner reads the forms before they are
  merged.

## Part B: where the time goes on a large package

`profile.py`, beside this file, on another machine than the owner's. It
changes nothing of the tool, commits only in clones it makes under the
folder it is given, and pushes nothing. It runs none of the replay's
rows: it takes `apple/swift-collections` at c33ed4eb, which is the merge
commit of no row and not of the pilot, and changes made up for the
purpose on top.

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
   change, for one with one change listed and for one with three.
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

**The model.** The time of both checks is put together from the measured
parts, for 0, 1 and 6 small changes tried:

    fail-before = 2 x (plain build + workers1)
    mutants     = coverage build + coverage run
                  + plain build + (2 + n) x serial     (nothing tried: the
                                                        listing alone)

That is the tool with A2 built, since A2 is part of this step whatever
is measured: an idea is not to be let through for what A2 saves already.
Today's time stands beside it. The arithmetic of each idea is in
`model()` in `profile.py`, written before the run.

**Two ideas are decided by this run:**

| Idea | Measured by |
|---|---|
| I3 four test processes in fail-before | `workers4` against `workers1` |
| I4 four workers in the mutation tool | `tool-workers`, with what more workers cost outside the changes' own runs |

1. It takes a quarter or more off the time of both checks for a change
   with 1 or 6 tried. The mutation tool uses no more workers than there
   are changes, so I4's figure for 6 is an estimate from three at a
   time, and is reported as that. No number is rounded before it is
   compared.
2. For I3, each test has the same outcome by name as in the way it
   replaces, and no test fails in either; for I4, each of the three
   small changes has the same verdict in the mutation tool's own record,
   and none timed out or was tried again. The package turns on
   randomised tests, so if two runs *of one way* differ, this is
   unknown. So it is if a name cannot be told from another.
3. It undoes no rule in `PLAN.md` and no earlier decision.

All three: it is built in this step. 1 and 2 but not 3: it is put to the
owner with the numbers. Not 1, or 2 unknown or failed: it is not built,
and the report says so. The quarter is this session's choice and follows
from nothing measured. Known beforehand under 3: I3 goes against the
reason fail-before runs one test at a time (step 6 of Phase 1), so at
most it becomes something a project asks for in its configuration.

**Five are reported and not decided:**

- *I1, the list first.* Built as A2. What it saves is reported.
- *I2, coverage only once a change survives.* Where one survives, the
  run with coverage is only put off, and takes a build of its own, so it
  costs time whatever is measured. Where none does, it saves what
  coverage adds to one build and one run. Both are reported.
- *I5, the tests in release.* Not a change of the tool: a project can
  ask for it in its configuration today, and this package's own CI runs
  its tests that way too. Release can change which code and which tests
  there are, and one way of running is measured, not each.
- *I6, first the test targets that can reach the change,* for the runs
  of the small changes alone: the first runs and fail-before stay whole.
  Reported: the time if every change is caught there, the time if none
  is, and the share caught at which it starts to pay. It could only ever
  be a first pass. The tests of `apple/swift-argument-parser` start
  programs the package builds, and `ArgumentParserExampleTests` does not
  declare that it depends on them, so "no test target that depends on
  it" is not "no test that runs it".
- *I7, one first run for both checks.* That run would be with coverage
  and as fail-before runs its tests, which is not measured here.

Seconds are of the machine that ran it, and neither the owner's nor a
runner's; the shares are what is compared. So this run cannot say that a
change does or does not fit a job on GitHub.

- **Z6.** Every command of the seven stages ended, n of n. And the
  model's time for `telltale mutants` on one small change, as the tool
  is today, is within a quarter of what `tool-one` took. If it is not,
  the model is wrong, and no idea is let through. The model of
  fail-before rests on the replay's kept times, above, and not on this.

## Part C: the small ones, in order

1. **A job that runs out of time keeps nothing**, and 2 of 24 rows had
   no receipt for that. Built whatever part B shows. One deadline covers
   both checks: each command takes `--time-limit`, of the whole of its
   run and not of one part, and at the limit writes its output with that
   as the reason. Fail-before runs first, since the time of the other
   grows with the change. `checks.sh` gives each what is left, and keeps
   back what the receipt and its upload need. The workflow counts from
   the start of the job, so that a slow setup is counted too. A check
   with no time left is not started, and the receipt says so.
   **Z7,** on small made packages, each ending with 0 and a receipt that
   gives the reason and no count for what did not end: mutants over the
   limit; fail-before over it; nothing left for mutants; each check
   alone; and a limit that comes while a command's own children run, and
   none of them left running after it.
2. **A job that succeeds keeps its log.** The logs are uploaded always,
   as the receipt is, in both forms of the workflow, and with them the
   tests' own logs, which stay in the work folder today, so that which
   test failed can be read. **Z8:** `checks.sh` leaves them after a run
   that succeeds, here; and on GitHub the first pull request after the
   merge has them, since a pull request runs the default branch's tool
   and scripts.
3. **A removed call of several lines** is shown with the line it starts
   on: "lines 167 to 178", and the first line's text. The start is found
   as above, and only by an exact match: the first line of the matched
   text that is not blank or a comment. Without one the line is shown as
   now. `mutants.json` gains a field for such a change alone, and the
   receipt's own data and `receipt.json` carry it. Which lines count as
   changed stays as it is, and so does the line in SARIF and in the
   annotations. **Z9:** 29 of 29 matched, 7 of 29 with an earlier start,
   and row 2 not among them; a call with characters of more than one
   byte before its end; one that starts above the changed lines; two
   that end on one line and start on others; and no other expected file
   of `mutants` changes.
   Decision 13 adds a column to SARIF "if the output of `telltale
   mutants` changes for another reason", which this is: the owner's to
   say whether it is added now.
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
repository calls, which is the owner's to ask for. Of what step 2 saw
and left: the signal mask a command inherits is looked at in C1, whose
limit rests on ending commands; the wait of 50 ms, a folder given for
`--tool`, and the time GitHub shows on an unchanged comment stay left.

**Z10.** Nothing else changes: the whole set of `regression/`, run at
the commit this step starts from on the machine it will be run on, and
again after each change below. Every case that no part above names is as
the kept files have it. A case the first run finds different is looked
into before any code is changed, and is unknown, and not the machine's
fault, until its cause is shown.

**Z11.** Nothing private in what the step keeps.

## Order

Each is a branch and a pull request of its own, with one review from
outside, and the set run on the other machine before it is merged.

1. The set at the starting commit, and `profile.py`, on that machine.
2. A1 and A2.
3. A3 and C4: the owner settles the words first.
4. C1 and C2.
5. C3.
6. Those of I3 and I4 that the rule lets through, if any.

Then the report. After it, C5 and a second sort are the two candidates
for what comes next.

## Addendum 1: what the owner said, the other machine's run, and the form of each part

Written on 2026-12-23, before any code of the tool is changed. Nothing
above is changed.

**The owner's answers** (decisions 37 to 39 in `PLAN.md`): the scope and
the order stand; a change of comments alone leaves fail-before out too;
no column is added to SARIF now. The four parts that part B does not
decide are built one after the other on one branch, `phase4-step4`, and
reviewed from outside once at its end, and not as a pull request each.

**The other machine's run**, as it was told to this session. The files
are not kept here yet, so the report is to say what they hold.

- *The set at the starting commit* (Z10): 60 of 61 cases as expected, 0
  that differ, and 1 unknown, `commands/phase3-step9-accept`, in whose
  check K4 `sandbox-exec` was ended by signal 9. Why is not known, so it
  is unknown there and not that machine's fault.
- *`profile.py`*: 10 of 22 commands ended. The builds and the lists did.
  No run of the tests did: the machine has macOS 26.6.2 and the SDK of
  Xcode 27.2, and the 12 test bundles of `apple/swift-collections` did
  not load there, for want of the symbol `_swift_dereferenceBorrow`. So
  Z6 is not met, I3 and I4 are unknown, and by the rule neither is
  built. They wait for a machine that runs macOS 27.

**A1 is held to by the files' bytes, not by a diff.** A file is of
comments alone if, with its blank lines and its lines that start with
`//` left out, the version before and the one after are the same lines,
byte for byte and in order. That is what "every line added and every
line taken away" says, and no setting of git's can hide a line from it.
`Git.swift` then need not keep the lines a diff takes away. Both
versions are ordinary files of one mode. One mark is added to the list:
`#_sourceLocation`, which gives a line's number as `#line` does.

**A1 and A2 in the outputs.** No schema changes. `mutants.json` of a run
that built nothing has no `baseline`, as it has none today where no
source line changed, and is `judged` with 0 changes listed.
`fail-before.json` is `notDeterminable`, with the reason. The receipt
says that nothing was built only where `mutants.json` has no `baseline`,
so that a receipt made from an older output does not say it.

**A3, what stays and what goes.** Everything a receipt says today it
still says, once. To keep it no longer than it was, the three bullets
that divide the changed lines become one paragraph, with the same counts
and denominators; the line of the test arguments moves below what comes
first. With one file undone, C4's sentence reads "What changed in it was
undone together, so this is of the change as a whole, and not of each
line."

**C1, the forms.** `--time-limit <seconds>` is of the whole command,
from its start. A command `telltale` started is ended at that time with
everything of its session, and not of its process group alone, since the
mutation tool gives what it starts groups of their own; and it starts
with no signal held back. With 0, or with a time already past, nothing
is built, and the output says that no time was left. `checks.sh` reads
the deadline from the environment, `TELLTALE_DEADLINE`, in seconds since
1970, and without it sets no limit, as today: so a workflow and a base
branch of different commits still go together. The workflow notes the
time at its first step, and gives 41 of the job's 45 minutes. The other
4 are for the receipt, the comment and what is kept; that number is this
session's choice and follows from nothing measured.

**C3, the form.** In `mutants.json` and `receipt.json`, a removed call
that starts on an earlier line has `startsOn`, with the line's number
and its text. In the receipt it is an item of its own, "`path:178`,
lines 167 to 178: `self.withUnsafe…`".

**What is run where.** On the owner's machine: the unit tests, single
new or changed cases of the set, and the checks of Z1, Z4, Z7 and Z9,
which read kept files or build packages of a few lines. On the other
machine: the whole set.

## Addendum 2: the receipt's words, and the limit and the start of a call in detail

Written on 2026-12-23, after A1 and A2 were built and before any code of
A3, C1, C2, C3 or C4 is changed. Nothing above is changed. The owner
reads the receipt's words before anything is merged.

**A3, the words that come first**, n, m and so on being counts, and the
singular where a count is one:

- *some unnoticed*: "**No test noticed n of the m small changes listed,
  on l of the c changed lines:**", the list, "A change no test noticed
  is not proof of a missing test. Some changes cannot alter what the
  code does.", and, if any is not determinable, "d of the m are not
  determinable."
- *some listed, none unnoticed*: "**A test caught k of the m small
  changes listed, on l of the c changed lines.**", where l is the lines
  that a change is listed for; "d of the m are not determinable." if any
  is; and "Nothing is said of the other o lines." if there are others.
- *listed, and none could be determined*: "**None of the m small changes
  listed gave an answer:** they are not determinable, on l of the c
  changed lines." No count of noughts beside it.
- *none listed*: "**No small change was listed on any of the c changed
  lines, so nothing is said here of whether a test would notice one.**"
  With every one of them blank or a comment, that is said in place of
  "on any of": "**Each of the c changed lines is blank or a comment, so
  no small change was listed, and nothing is said here of whether a test
  would notice one.**" After either, "Nothing was built for this and no
  test was run." where that is so, and only there.
- *no line in a source file*: the sentence of today, and it is not said
  again below.
- *nothing judged*: "**No small change to a changed line was judged.**"
  and the reason.
- *not run*: "**Whether a test would notice a small change to a changed
  line was not looked at:** that check was not run."

**A3, what comes below.** The line of the test arguments, then "Without
the change" as today with C4's sentence, then "With a small change on
each changed line": the changed lines divided, in one paragraph; the
tables, where they are today; the note on changes tried on other lines;
and the list of those not determinable. A check that was not run has
"Not run." under its heading, as today, and nothing else.

**One thing a receipt says today is wrong, and is put right here.**
Where nothing was judged and no change is listed, it says that for some
lines "no small change was listed, which says nothing about their
tests", as if the mutation tool had been asked and had found none. It
may not have been asked, or may have failed. It then says that no small
change is given for those lines since nothing was judged.

**Z4 holds rows and not every receipt to "no longer than it was".** A
receipt with a check not run gains the line that says so first.

**C1.** At the limit the command ends the check: what was judged until
then is not reported in part, and every change listed is not
determinable, for that reason. Git's own first commands, which find the
two commits, are not under the limit, so that there is always an output
that names them. A command that `telltale` ends at the limit gets the
same ten seconds between being asked and being killed as today.

**C2.** The logs kept are `checks.sh`'s own and, copied from the work
folder at its end however it ends, those of each run of the tests and of
the mutation tool.

**C3.** Two removed calls that end on one line and start on different
ones are two items in the receipt. The heading's count of lines is of
lines, as before, and not of items.

## Addendum 3: what the review of the built parts changed

Written on 2026-12-23, after the four parts were built and reviewed from
outside, and before what the review found is put right. Nothing above is
changed. Where this differs from Addendum 2, this holds.

The review was made twice by one reviewer. The first was cut short by
the reviewing service and left one finding. The second was asked about
correctness alone, and not about security, and made eight.

**The receipt's words.**

- *"Is blank or a comment" was more than is known.* What is counted is a
  text rule: a line that is blank or starts with `//`. Inside `"""` such
  a line is text, and in the case `comment-in-text` a test fails for it.
  So the receipt says "is blank or starts with `//`", in the lead and in
  the paragraph that divides the lines.
- *Some listed, none unnoticed:* "**A test caught k of the m small
  changes listed for l of the c changed lines.**", and not "listed, on
  l of", which could be read as that a change was caught on each of
  those lines.
- *None listed, and nothing built:* "Nothing was built for this check
  and no test was run." stands at the end of the paragraph under "With a
  small change on each changed line", where the heading says which check
  that is, and not in the lead. There it could stand right above a run
  of the tests by the other check.
- *Nothing judged, one change listed:* its reason is pointed to as the
  reason above, as it is for several, and not given twice.

**The reason of a change of comments alone** was "every line the change
touches … is blank or a comment". Where comments move past a line of
code, git can give that line as removed and added, though it is the
same. It says instead that the change alters the files in blank and
comment lines alone, which is what A1 holds it to.

**Two findings change no code.**

- A command that ends by itself in the 50 ms between two looks at it
  keeps its result, also where the limit came in between. What it gave
  is whole and true, no other command is started after it, and to throw
  it away would lose an answer for some milliseconds. The documents say
  so.
- The start of a removed call is looked for with white space left out,
  also inside a string. The text and the file are of one commit, so a
  difference in white space alone does not come up, and it could not
  move the line that is found.

**An expectation that was wrong.** Z9 says that no other expected file of
`mutants` changes. One does: `mutants/resumed` holds a removed statement
on lines 3 to 5, and now has the line it starts on, as C3 asks.

## Addendum 4: what the review of a fork's pull request changes

Written on 2026-12-23, after the whole set was run on the other machine
at `d97bda8` (84 of 84 cases as expected; Z4, Z7 and Z8 as expected) and
after a second review, by another reviewer, of what a pull request from
a fork can do to the parts built here. It found eight things, none of
them of a token, a secret or code run in the workflow with rights to
write. Seven are put right, and this was written before any of them was.
Nothing above is changed. Where this differs, this holds.

**1. The receipt says which lines it counts, and which files were
kept.** A change of a manifest and one comment was led by a sentence on
"the 1 changed line", and the manifest was named nowhere.

- In the lead, "changed lines" becomes "changed lines of Swift source
  files" wherever lines are counted, and "the 1 changed line of a Swift
  source file" for one of one. The paragraph below says "added or
  changed in Swift source files, tests and manifests not counted". The
  sentence for a change with no such line says "Swift source file" too.
- Fail-before keeps manifests and tests as they are. A manifest that
  changed is always named, since nothing that changed in it is tried:
  "The others were kept: the manifest `Package.swift`, and tests. A
  manifest is not undone, so what changed in it was not tried." With no
  manifest among them, "The others are tests, and were kept."
- Where fail-before is not determinable the receipt said nothing of the
  files kept. It now names them: "Kept and not undone: the manifest
  `Package.swift`, and the test file `Tests/…`. What changed in them is
  not judged here." Two test files at most, and how many more.
- The names are in `fail-before.json` already, so `receipt.json` does
  not change, and Z4 holds as it is: the same bytes, and 0 of 22 longer.

The early end itself stays: with the manifest kept in both, the two
builds would be of the same code.

**2. Runs of backticks in recorded text are shortened** before the text
is put in a code span, so that the fence stays short whatever the text
holds. A run of more than 8 becomes 8 and "…".

**3. A path is read as the path it is.** Every path given to git for a
file of a commit is literal, and what git answers with has to be that
path.

**4. The logs kept have a limit:** 500 files, the last 5 MB of each, and
100 MB in all, in the order the checks ran. If something is cut or left
out, `checks.sh` says how many of how many. These numbers are a choice
and follow from nothing measured.

**5. No name of a file is printed by `checks.sh`.** What copying the
logs has to say goes to a file among the logs, and only folders named
`attempt-` and a number are taken for the mutation tool's attempts.

**6. An output that contradicts itself is refused,** as one whose counts
do not add up is: a small change tried and nothing built; a result for a
small change and nothing judged; lines or changes given and the lines
said not to be counted.

**7. The first list of the receipt leaves room for what follows it.** At
most 5 changes of a line are shown, those no test noticed first, and
then how many more of how many. The list takes at most 30,000 bytes, and
the lines left out are counted. A comment is cut at 60,000.

**Left for a later step.** A comment in the source can tell the mutation
tool to leave code out. The list is then empty and the check ends early,
and the receipt says that nothing was listed and not why. It says of no
test that it passed. It is to say why.

- **Z12.** `checks.sh` with a stand-in for `telltale` that builds
  nothing: more files than the limit, one longer than its limit, and
  more in all than the limit, each with what was left out said as n of
  m; names of files with line ends and other characters, with none of
  them in what the script prints; a folder whose name only begins as an
  attempt's, which is not taken; and a status that is the same as
  without all this.
- The words above change expected receipts of the set, and Addendum 4
  changes nothing else in it: no `receipt.json`, no `receipt.sarif` and
  no output of a check.

## Addendum 5: what a review of those changes found

Written on 2026-12-23, after a third reviewer read and tried the changes
of Addendum 4, and before what follows is put right. It found six
things. Five are put right here and one is not. Two sentences of item 1
of Addendum 4 were not true as built: "a manifest that changed is always
named", and "the names are in `fail-before.json` already". Where this
differs from Addendum 4, this holds.

**1. What was kept is known however fail-before ends.** `filesKept` was
filled in only once the tests had passed with the change. With tests
that fail, with too little time, or with a file that stops the sorting,
it was empty or cut short, and the receipt named no manifest.

- The manifests a change touches are told by their paths alone, so they
  are listed before anything is copied or built, and are in the output
  whatever comes after.
- As soon as the files are sorted, the output has every file that is
  kept. If a file stops the sorting, it has the manifests, also those
  behind that file, and what was sorted before it.
- So `fail-before.json`, and the counts of kept files in `receipt.json`,
  change for a run that ended before its files were undone. Nothing else
  in either does, and no result changes. Z4 reads kept outputs and holds
  as it is. The case `failing-with` of the set has a manifest and a test
  in its change from now on, so that the set holds this.

**2. The receipt says which files its lines are counted in.** The check
counts lines of Swift files of library, executable and macro targets. A
build tool's plugin and a file of no target are Swift too, and "the
changed lines of Swift source files" was not true of a change with
those.

- In the lead: "changed lines counted in Swift source files".
- For a change with no such line: "No line was added or changed in a
  Swift file of a library, executable or macro target, so there was no
  line to try a small change on, …".
- In the paragraph below: "added or changed in Swift files of library,
  executable and macro targets: …".
- What is not counted is given as a number wherever it is not 0: "Not
  counted: 3 changed lines in test files, and 2 in other Swift files,
  such as a manifest, a plugin's file or one of no target." It stands
  right behind the lead where no small change is listed, since there the
  lead could read as if nothing else had changed, and in the paragraph
  below otherwise. The numbers are in `mutants.json` already, and
  `receipt.json` does not have them.

**3. The changed lines are read from git's diff by bytes.** A line whose
text starts with a character that joins the one before it was not seen
as added, and what followed it was counted wrongly. This is older than
this step. A line of a hunk is told by its first byte, and a file's name
is read the same way. A diff whose hunks do not hold as many lines as
they say is refused, and not read as far as it goes.

**4. One more output that contradicts itself is refused:** nothing
judged, and small changes tried and not reported.

**5. Not put right: the test arguments in the receipt have no limit** on
how many are shown, and stand before the result of fail-before. They
come from the configuration, which is read from the base branch. Only an
output that was made up can have others, and such an output can say
anything else as well, which the note on a fork's receipt says.

**6. The record of what is left for a later step was too narrow.** A
comment in the source can tell the mutation tool to leave out all that
follows, one line, or one declaration. If nothing is left, the list is
empty and the check ends early. Otherwise the lines left out are among
the "other lines with no small change listed, which says nothing about
their tests". In neither case does the receipt say why, and it is to say
why.

**7. The rule on length stays, and the words give way.** With the
wording of item 2 as it was first built, Z4 (b) failed: 9 of the 22 rows
(03, 04, 07, 08, 09, 13, 18, 19 and 23) were each one line longer than
they were. The rule is not changed for that. Three sentences are made
shorter instead:

- Where one file was undone: "It was undone as a whole, so this is not
  of each line." in the place of "What changed in it was undone
  together, so this is of the change as a whole, and not of each line."
- In the paragraph on how the lines divide, the last part ends with the
  count, "3 of 8 have small changes listed, 4 in all.", without "to see
  whether a test fails", which the heading and the lead tell already.
- In that paragraph, which starts with the lines added or changed: "Not
  counted: 33 in test files, and 2 in other Swift files, such as …".
  Behind the lead it stays "33 changed lines in test files".

With those three, 21 of 22 rows held and row 19 was a line longer by one
word. Two of the sentences could also be misread: "it" as the change and
not the file, and "4 in all. Not counted: 108" as a number of small
changes. So, in the place of what the three points above say:

- The paragraph starts "167 changed lines are in Swift files of library,
  executable and macro targets: …", with the words the lead has.
- It ends "Not counted: 114 lines in test files, and 2 in other Swift
  files, such as …".
- "That file was undone as a whole, so this is not of each line."

**8. "Not counted" is the whole list where the lead has nothing to
show.** The same reviewer read the changes of this addendum and found
one more thing. Lines that were only removed, and files that are not
Swift, are not counted either, and the receipt did not say so. With a
test that fails, or too little time, fail-before does not say how many
files it was to undo, and then a removed line was shown nowhere.

- Where no small change is listed, or no line is counted, the lead
  always ends: "Not counted: lines that were only removed, files that
  are not Swift, 3 changed lines in test files, and 2 in other Swift
  files, such as a manifest, a plugin's file or one of no target." A
  number that is 0 is left out, and with both left out it is "Not
  counted: lines that were only removed, and files that are not Swift."
  It is the same behind the reason of a check that judged nothing and
  has nothing listed. Where the lines were not counted at all, nothing
  is said of it, as before.
- The sentence for a change with no such line ends "…, and this check
  says nothing of the change." It said "of the other files of the
  change", which is not true of a line removed from a file it looks at.
- The paragraph on how the lines divide is of changed lines, and says
  what it said.
- Z4 (b) holds with this: 22 of 22.

**Left for a later step too.** `fail-before.json` does not name the
files that were to be undone where the check ended before it undid them.
Where no small change is listed, the receipt then says what is not
counted and not which files. Where one is listed, it does not say at all
that lines only removed and files that are not Swift are not counted: a
receipt can lead with "A test caught 3 of the 3 small changes listed",
and a line removed beside them is shown nowhere if fail-before gives no
answer. A test that fails does not lead there, since nothing is judged
then; a submodule, test code in a library target or too little time can.

## Addendum 6: the two things that were left, put right after the merge

Written on 2026-12-24, after the step was merged (pull request 19) and
before any code of what follows is changed. The owner asked for both to
be put right on a branch of their own, `phase4-step4-closeout`. Nothing
above is changed. Where this differs from Addenda 4 and 5, this holds.

**1. A comment that tells the mutation tool to leave code out is said**
(left in Addendum 4, and item 6 of Addendum 5). The pinned tool reads a
comment of any kind whose first word is `muter:disable`, which holds
until a `muter:enable` or the end of the file,
`muter:disable-next-line`, or `muter:disable-declaration`. It lists
nothing for what such a comment covers, and does not say so.

- *The rule is on the text.* A line that holds the bytes `muter:disable`
  is one, in every file whose changed lines are counted, and wherever in
  the file the line is, since a comment far above a changed line can
  cover it. What a comment covers takes a parser to tell, and there is
  none here. So the rule finds each such comment, and also a string or a
  sentence that only names the word. The receipt says no more than that:
  where the text is, and what a comment that starts with it does. It
  does not say which lines were left out, or that any was.
- *In the outputs.* In `mutants.json` such a file has `muterDisable`,
  the numbers of those lines. `receipt.json` has `muterDisable` under
  `withEachLineChanged`, as places. Both are absent where there is none,
  so no output of a change without such a comment changes, and neither
  schema gets another name.
- *In the receipt*, as a paragraph of its own at the end of what comes
  first, whichever of the forms that has: "**Small changes may be
  missing:** `muter:disable` is at `Sources/Lib/Lib.swift:3`. A comment
  that starts with it tells the mutation tool to list no small change
  for some of the code in its file." Three places at most, and how many
  more. A place is recorded text, and in a code span as every other is.
  The words in bold are left out where no small change could be missing:
  where every counted line is blank or starts with `//`, and where
  nothing was judged and nothing is listed.
- `telltale mutants` says it in its summary for a terminal too.

**2. What was to be undone is known however fail-before ends** (left in
Addendum 5). Two fields in `fail-before.json`, each absent where it
would be empty:

- `filesToUndo`: the files that were sorted as ones to undo, and were
  not undone since the check ended before that.
- `filesNotSorted`: the files the check had not sorted when it ended:
  all but the manifests where it ended before the sorting, and where a
  file stopped the sorting, that file and those behind it. Whether one
  of them was to be undone or kept is not known, so they are not among
  the others.

With these, each file of the change is in exactly one list of the output
however the check ends: put back, removed, kept, to be undone, or not
sorted. An output that has something undone, or a result other than "not
determinable", and one of these two is refused. `receipt.json` does not
change. An output of before this has neither field and is read as it was.

- *In the receipt*, where fail-before is not determinable, before the
  sentence on the files kept and in one paragraph with it: "Not undone,
  as the check ended before that: `Sources/Lib/Lib.swift`." Both lists
  are named there, five files at most, those that are not Swift first,
  since the other check counts nothing in them, and then how many more.
  "What changed in them is not judged here." is then of all of these.
- For a change of comments alone the output has the files and the
  receipt does not name them. The reason given says already that the
  files to undo differ in blank and comment lines alone, and a short
  receipt stays short.

**3. Where small changes are listed and fail-before gives no answer, the
receipt says what neither check looked at:** "So lines only removed and
files that are not Swift, which the other check does not count, are not
judged." No answer is: not determinable, not run, and that the tests do
not build without the change. It stands right behind that answer, under
"Without the change", since that is the check that would have looked at
them. Where the tests do not build it stands behind the count of the
files undone. Where no small change is listed, the lead says it already,
and it is not said twice.

**What decides.**

- Unit tests for each sentence above, for its absence, and for what is
  refused; for a comment of each kind the pinned tool reads; for text
  made to break out of a code span; and for the five lists, that each
  file of a change is in exactly one, for an end before the sorting, at
  a file that stops it, and after it.
- The pinned tool itself, on a small package: with a `muter:disable`
  above the changed code its list is empty and the receipt says why.
- Z4 holds as it is, 22 of 22 in (b) and (c). Its rows are outputs of
  before this, two of them, 10 and 19, with small changes listed and no
  answer of fail-before, and one, 1, whose tests do not build.
- In `regression/expected/` nothing changes but this. `fail-before.json`
  gains a list in 8 cases: `failing-with`, `inherited-across-targets`,
  `inherited-in-support`, `no-time-left`, `over-the-limit`,
  `p3-broken-manifest`, `p3-comment-only` and `tests-in-library`.
  `receipt.md` gains words in 6: `fail-before-alone-not-determinable`,
  `fixture`, `no-time-left`, `over-the-limit`, `p3-source` and
  `removed-calls`. No other output of a check, no `receipt.json`, no
  `receipt.sarif` and no annotation changes. No case is added, so the
  set stays at 84, and it is run whole on the other machine once this is
  pushed.

## Addendum 7: item 3 of Addendum 6 in other words and another place

Written on 2026-12-24, after items 2 and 3 of Addendum 6 were built and
before what follows is. Addendum 6 says that Z4 holds with them. It did
not: with the sentence of item 3 behind the reason, row 19 was a line
longer than it was, 69 for 68, and (b) held in 21 of 22. As in item 7 of
Addendum 5, the rule on length stays and the words give way. Where this
differs from Addendum 6, this holds.

- The sentence is "Lines only removed and files that are not Swift are
  not judged here, and not counted below." Here is the check that undoes
  the change, and below is the one that changes lines.
- Where fail-before is not determinable it ends the paragraph on the
  files, behind "What changed in them is not judged here.", and is a
  paragraph of its own where there is none. Where the tests do not build
  it ends the paragraph that starts with the count of the files undone,
  since "The others are tests" would otherwise stand apart from that
  count. Where the check was not run it stands behind "Not run."
- That paragraph says "Kept: the test file `…`" in the place of "Kept
  and not undone: …", which is what makes the room in row 19. So
  `receipt/p3-tests-only` changes by those words too, and `receipt.md`
  changes in 7 cases and not in 6.

## Addendum 8: what the review of the close-out changes

Written on 2026-12-24, after a review from outside read Addenda 6 and 7
and what was built for them, and before what follows is put right. It
found four things, one of them medium and three low. All four are put
right. Where this differs from Addenda 6 and 7, this holds.

**1. A file's text is the commit's, whatever the tests write.** The text
of a changed file was read from the folder the unchanged project was
tested in, after its tests had run there. A test that writes over a
source file could then hide a `muter:disable` that had kept a change
from the list, or show one the commit does not have. A line's text and
the start of a removed call were read the same way, which is older than
this step. The text is now read once, when the folder is made and before
anything runs in it. No output changes where no test writes over a
source.

**2. The number of a line is never cut off.** A place, `path:line`, was
cut as a whole at 120 characters, and lost its number where the path is
that long. The path alone is cut, and the number stays, in the sentence
on `muter:disable` and in the lists of small changes.

**3. A name with nothing to show is said to be one.** A file whose name
is only spaces, line ends and the like stood in the receipt's lists of
files as "(nothing)", and "Not undone, as the check ended before that:
(nothing)" says the opposite of what is so. In a list of files it is "(a
name that cannot be shown)". The output of the check has the name.

**4. The terminal's summary of fail-before gives the whole.** Where
nothing was undone it gave its counts apart and with no total, though
every file of the change is now known. It is one sentence, as where
something was undone: "Of the 6 file(s) of the change none was undone: 1
to be undone, 0 not sorted, 4 kept as tests and manifests, and 1 kept as
no target's."

**What decides.** A unit test for each, that fails without the change; in
the first, a run whose tests write over a source file with the comment,
and one whose tests write it into one without. Z4 holds as it is. No
expected file of the set changes.
