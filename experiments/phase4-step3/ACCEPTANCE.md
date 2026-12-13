# Phase 4, step 3: a replay that the owner sorts

Written on 2026-12-13, before the harness and before any run. If a rule
below turns out to be wrong, the report says so. It is not changed here
after the fact, but for one case that is named under "A change before
the sort".

## Why

No step so far has asked whether a reviewer does anything with a
receipt (decision 33). Phase 0 asked whether fail-before can give an
answer, the steps of Phases 1 to 3 whether the tool's answer is right
and whether it reaches a pull request, and steps 1 and 2 of this phase
whether the tool stays as it is and what one check costs. A receipt can
be right, arrive in time, and still be something a reviewer reads past.

This step makes receipts for merged pull requests of public packages
and has one reader, the owner, say of each what they would have done
with it as that pull request's reviewer. No model sorts a receipt, and
this session says nothing about what a receipt shows before the owner
has sorted it.

The owner decides after it whether an outside project is asked to try
the tool (item 4 of Phase 4 in `PLAN.md`).

## The sample

Chosen by rule, before anything runs.

- **Packages.** `apple/swift-argument-parser`, `apple/swift-collections`
  and `swiftlang/swift-markdown`: the three of Phase 0, each of which
  builds and tests here with `swift build` and `swift test` alone.
- **Pull requests.** Merged into the default branch on or after
  2025-06-08, Phase 0's bound. GitHub lists at least one changed file
  under `Sources/` whose name ends in `.swift`, and at most 10 changed
  files. Nothing is asked about tests: a reviewer gets a receipt for a
  change without tests too, and Phase 0's rule, which asked for a
  changed test file, would leave those out.
- **Head and base.** The head is the merge commit and the base is its
  first parent, as in Phase 0. A pull request is left out, and the next
  one taken, if the files that differ between those two commits are not
  the files GitHub lists for it: a rebase merge of several commits, or
  a change that had landed before. Each one left out is kept with its
  reason.
- **How many.** The 8 most recently merged of each package that the
  rule takes, 24 in all, or fewer where a package has fewer. The 9th of
  each is the pilot (below) and is not in the sample.
- **Order.** Row 1 is the most recent of `apple/swift-argument-parser`,
  row 2 that of `apple/swift-collections`, row 3 that of
  `swiftlang/swift-markdown`, row 4 the second most recent of the
  first, and so on. Every later file of this step uses that order and
  those numbers.
- **Kept.** `sample.json` holds, for each row: the package, the pull
  request's number, the day it was merged, the merge commit, its first
  parent, the number of changed files, whether Phase 0's sample has it
  and with which category, and whether step 7 of Phase 3 replayed it.
  It holds no title and no name of a person. What GitHub answered is
  kept beside it, trimmed to the fields the rule reads, so that the
  rule can be applied again without the network. `sample.json` is
  committed before any pull request of it is run, and is not changed
  afterwards.

Some of the 24 will be pull requests the tool was built against: Phase
0's sample is the 25 most recent of each package that also changed a
test, and the acceptance cases of Phases 1 to 3 came from it. They are
kept and marked, and the report gives its counts with and without them.

## What is run

For each row, one at a time, with four jobs (`TELLTALE_JOBS=4`):

1. A new clone of the package, from the clone under `.work/repos/`
   after a fetch, with the merge commit checked out. The clones under
   `.work/repos/` are not otherwise touched.
2. `action/checks.sh`, the script the workflow runs, with telltale as
   this branch builds it, the mutation tool at the commit the trial
   pinned, the first parent as the base, and the package's
   configuration:
   - `apple/swift-argument-parser` and `swiftlang/swift-markdown`: no
     test arguments.
   - `apple/swift-collections`: `--traits
     UnstableHashedContainers,UnstableContainersPreview,UnstableSortedCollections`,
     which is what Phase 0 ran it with and what upstream's job for all
     traits uses.
   Both checks run, as they do without `"checks"`.
3. **A limit of 40 minutes** on that script, from its start. A job on
   GitHub has 45, and its setup took 36 to 162 seconds in step 2's
   second trial. At the limit the harness ends the script and all it
   started, and the row has no receipt, with the reason "the checks did
   not end in 40 minutes". A script that ends with status 1 could not
   run the checks: that row has no receipt either, and its reason is
   the script's last line.
4. **Fail-before a second time**, alone, with the same arguments and a
   limit of 20 minutes, for each row whose first `fail-before.json`
   names at least one test, as failing without the change or with it.
   The harness records whether the second output is the first, byte for
   byte. The receipt the owner reads is the first run's. Step 2 saw the
   check name a test that had failed by chance; a reader of a receipt
   cannot see that, and a second run can.

The tool is not changed in this step. If a file under `Sources/`,
`action/`, `.github/` or `regression/` does change, the set in
`regression/` is run again and the report says why the file changed.

**The pilot.** Before the sample is run, the harness runs the 9th most
recent pull request of each package in the same way, to see that it
works and how long a row takes. The pilot's rows are not sorted and are
in no count. If the pilot shows a fault in the harness, the harness is
changed and the pilot run again; the sample, the limits and the
configurations above are not changed for what the pilot shows, and if
one of them proves wrong the report says so.

## What the owner is given

`sheet.md`, written by the harness from the runs' files. For each row:
its number, the package, the pull request's number and its address on
GitHub, and either the path of its receipt or the words "no receipt"
with the reason the rule above gives. Nothing else is on the sheet: no
title, no summary, and no word about what a receipt shows.

The receipts are kept as the tool wrote them, `receipt.md`, one folder
to a row.

## How the owner sorts

For each row that has a receipt, in the sheet's order, the owner reads
the receipt as the pull request's reviewer would, with the pull request
open beside it, and gives two answers.

**What I would do with it.** One of four:

- **act**: because of the receipt I would do at least one thing I would
  not have done from the diff and a passing run of the tests: ask for a
  test, ask the author about a line, or read a line more closely. The
  owner names the line or the sentence.
- **lean**: nothing in it to act on, and because of what it says I
  would read less of the change than without it, and would believe it.
- **nothing**: it would not change what I do or what I read.
- **unreadable**: I could not tell what it says about this change, or
  would not read it at its length.

**Is something in it wrong.** One of three: **yes**, something in it is
false or points the wrong way, and what; **no**, so far as I looked;
**not looked**.

A row without a receipt is not sorted by anybody: the rule has given it
"no receipt".

The owner may stop after any row from the 12th on. The rows up to and
including the last one the owner sorted are the rows covered, *m* of
them, and every count below is of those *m*.

The owner's answers are kept in `sort.json` as the owner gave them.
This session copies them and does not complete them: where an answer is
missing or unclear it asks.

## What is counted by rule

From the runs' files alone, with no judgement, for each row and summed:

- whether there is a receipt, and the reason if not;
- fail-before's verdict and reason, and how many tests it names;
- for the other check, the counts the receipt gives: lines changed,
  lines for which a small change was listed, and of the changes listed
  how many a test caught, no test noticed, and were not determinable;
- the seconds the script took, and each check's;
- how many rows took more than 446 seconds: 40 minutes divided by
  5.38, the largest ratio of a runner's time to this machine's that
  step 7 of Phase 3 saw, so a row that might not end in a job's time on
  a runner;
- the receipt's lines, and how many receipts have more than 50, step
  7's bound for one screen;
- for the rows where fail-before ran twice, whether both outputs are
  the same bytes;
- for the rows Phase 0's sample has, Phase 0's category beside
  fail-before's verdict, as step 7 of Phase 3 compared them. This is a
  table and not an expectation: Phase 0 ran only the touched test
  targets of `apple/swift-collections`, and undid files the tool does
  not.

## Expectations of the harness and the run

Each is pass, fail or unknown, and none is about what a receipt is
worth.

- **Y1. The sample is the rule's.** The rule, applied to the kept
  answers of GitHub with no network, gives `sample.json` and the pilot.
  `sample.json` is committed before the first commit that holds a run's
  output.
- **Y2. Every row is accounted for.** Each of the sample's rows has a
  receipt, or "no receipt" with one of the rule's reasons. The report
  gives how many of each, of the sample's rows.
- **Y3. The harness leaves what it found.** After the runs, each clone
  under `.work/repos/` has the commit checked out that it had before
  and the same answer from `git status`, and `git status` here shows
  nothing outside this step's folder.
- **Y4. The tool is the one that was merged.** `git diff` from the
  commit this branch starts at shows no change under `Sources/`,
  `action/`, `.github/` or `regression/`; or the set in `regression/`
  was run again, with every case as expected.
- **Y5. Nothing private, and no person.** What this step keeps holds no
  path of this machine, no address and no name of the host, and the
  harness refuses to keep a file that does. The sheet and the sample
  hold no title of a pull request and no name of its author. A receipt
  names files and tests of a public package, as the tool wrote them.
- **Y6. The sheet says nothing of a receipt's contents.** Each of its
  rows is made only of the fields named under "What the owner is
  given".
- **Y7. The counts follow from the owner's answers.** The harness
  counts from `sort.json` and applies "What decides" below. Its own
  test gives it made-up answers that reach each of the rule's four
  ends, and answers that are incomplete, which it refuses.
- **Y8. The limit ends what it started.** The harness's own test runs a
  stand-in for the script that does not end and starts a process of its
  own; at the limit neither is left, and the row reads "no receipt"
  with the limit's reason. A run that is stopped and started again goes
  on with the first row that has no result, and does not run a row
  twice.

## What decides

The report gives every count with *m*, and for each package. Then, in
this order:

1. **Fewer than 12 rows covered.** The report gives the counts and
   recommends nothing.
2. **"Wrong: yes" for a quarter of the rows covered or more.** The
   report recommends that no outside project is asked yet, and that the
   next step is what the owner found wrong.
3. **Otherwise, "act" and "lean" together are half of the rows covered
   or more.** The report recommends asking an outside project.
4. **Otherwise.** The report recommends that no outside project is
   asked yet, and names the largest of three counts, since that says
   what the next step is about: "nothing", which pull requests the
   checks are worth running on; "unreadable", the receipt's words and
   length; "no receipt", the time the checks take. Where two are
   equally large it names both.

Whatever the report recommends, whether an outside project is asked is
the owner's to decide.

The quarter and the half are this session's choice and follow from
nothing measured.

## A change before the sort

The owner has not seen the four answers, the three, or the quarter and
the half before this file was written. If the owner wants any of them
otherwise before having read a receipt of the sample, the change is
written below this line as an addendum with its date, and the sort uses
it. After the owner has read a receipt, nothing here changes.

## What this step cannot show, known beforehand

- One reader, who built the tool, maintains none of the three packages,
  and reads each pull request after it was merged. What a maintainer
  would have done with a receipt at the time is not shown.
- Three libraries that are carefully tested, as Phase 0 said of its
  sample. On such a package fewer lines go unnoticed by a test than on
  most, so there is less for a receipt to show.
- The runs are on this machine. A runner took 2.2 to 5.4 times as long
  in step 7 of Phase 3, so a receipt here does not show that a job on
  GitHub would have ended with one.
- Some rows are pull requests the tool was built against (above).
- The configuration of `apple/swift-collections` is this step's choice
  for it. The package's own workflow runs more than one, and the tool
  takes one.
- The second run of fail-before is made only where the first named a
  test. A test that fails by chance with the change and passes by
  chance without it in both runs is not seen.

## Addendum 1: two things seen while the harness was built

Written on 2026-12-13, after the harness and the sample were made and
before any row of the pilot or of the sample was run.

**When fail-before runs a second time.** The rule above says: for each
row whose first `fail-before.json` "names at least one test, as failing
without the change or with it". The file names the tests that fail
without the change. Of the run with the change it gives two counts, the
tests there were and the tests that passed, and no name. So the rule is
read thus: fail-before runs a second time where the first output names
a test as failing without the change, or where its count of tests that
passed with the change is less than its count of tests with the change.
In step 2's first trial a test that failed by chance showed in both
ways.

**Head and base.** The rule takes a pull request whose merge commit and
first parent differ in the files GitHub lists. A rebase merge of several
commits whose last commit touches exactly those files would pass it,
though the two commits would not be the pull request's change. For the
24 rows and the three of the pilot, the lines added and removed between
the two commits were set beside the totals GitHub gives for the pull
request: the same for 27 of 27. Those totals are not among the kept
answers of GitHub, so `sample --check` does not repeat this, and the
sample is as the rule made it.

## Addendum 2: after a review that was cut short

Written on 2026-12-13, before any row of the pilot or of the sample was
run. A review from outside of the rules and the harness was ended by the
reviewing service before it wrote its findings. What it had tried by
then was read, and it showed these things in the rules. What it showed
in the harness is put right there.

**The rows covered are named before the first receipt is read.** The
rule under "How the owner sorts" let the owner stop after any row from
the 12th on, and took the rows up to the last one sorted as the rows
covered. That has two faults. Rows without a receipt that come after the
last row sorted were left out, so with receipts for rows 1 to 12 and
none for rows 13 to 24 the count would be of 12, and half of the sample
would be in no count. And the place to stop could be chosen with the
answers so far in view. In its place: before reading the first receipt
the owner says how many rows are covered, a number *m* from 12 to 24,
and `sort.json` holds it. The rows covered are rows 1 to *m*, with a
receipt or without. The owner sorts each of them that has a receipt. If
an answer for one of them is missing when the owner stops, the report
gives the counts of what was sorted and recommends nothing, as under 1
of "What decides". If none of the rows covered has a receipt there is
nothing to sort, and "What decides" is applied to the counts as they
are.

**More than 446 seconds** means more than 446, as the rule says, and not
more than the quotient it was rounded from.

**Y9. The mutation tool is the one the trial pinned.** The harness
records the checksum of the mutation tool it is given and, where that
file lies in a checkout of the mutation tool, the commit checked out
there. Pass: the commit is `29ed9407`, the one the trial pinned
(`experiments/phase1-step2/REPORT.md`), and no tracked file of that
checkout but `Package.resolved` differs from it. Otherwise unknown: the
harness cannot tell from an executable alone what it was built from.

**Y3 is unknown, not pass, without a record of each of the three clones
from before the runs and after.**

Two things more that this step cannot show, known beforehand:

- None of the 8 rows of `apple/swift-collections` is in Phase 0's
  sample, and 13 of the other 16 are. So the counts "without the pull
  requests the tool was built against" are of 11 rows, 8 of them of one
  package, and say little apart from the counts for each package.
- At a limit the harness ends the script's session and every process
  that names the row's folder. A process that left the session and names
  no such folder would not be seen.

## Addendum 3: after the review

Written on 2026-12-13, before any row of the sample was run. The review
was made again and ended this time, with six findings on the rules and
thirteen on the harness. The six are answered here. Where this addendum
and the text above it differ, this addendum holds.

**The rows covered are named before the sample is run.** Addendum 2 had
the owner name *m* before reading the first receipt. By then the sheet
shows which rows have no receipt, and the same answers with *m* at 12
and at 24 can reach different ends. So *m* is named before the first
row of the sample is run, and kept in `covered.json`, which is
committed before the run starts and is not changed afterwards.
`sort.json` no longer holds it.

**What must hold for the report to recommend anything.** "What decides"
is applied only if Y1, Y2, Y4, Y5, Y6 and Y9 pass. If one of them fails
or is unknown, the report gives every count as it is, says which
expectation did not pass, and recommends nothing. Y3, Y7 and Y8 are
reported and do not decide this: a clone that was changed, or a fault
of the harness's own test, is said, and the rows' outcomes stand if the
six hold.

**What a row's outcome is, and when a row is run again.** A row has one
of two outcomes. *A receipt*: the script ended with status 0 and left a
receipt that is not empty. *No receipt*, with one of these reasons and
no other: "the checks did not end in 40 minutes"; or "the script ended
with status *n*", followed by the script's last line where it wrote
one. A script that ended with status 0 and left no receipt, or with a
status other than 0 and 1, has no receipt, with the second reason. A
row without a receipt keeps none of the receipt's files, whatever the
script had written by then.

A row that has an outcome is never run again. A row has no outcome
where the harness itself failed before the script ended: the clone
could not be made, the run was stopped from outside, the machine went
down, or a process could not be ended. Such a row is run again from
nothing once the cause is put right, the harness records each such
start with its cause, and the report lists them. If the run is stopped
while fail-before runs its second time, the row's outcome stands as the
first run left it, and only the second run is made again.

**Two sets of counts.** What is counted by rule, from the runs' files,
is of all the rows of the sample. What the owner answers is counted
over the rows covered. The report gives each set also without the rows
Phase 0's sample has, with the number of rows left as its denominator.
"What decides" reads the owner's answers and the rows without a
receipt over all the rows covered, the rows Phase 0's sample has
included.

**"Wrong: not looked" is not "no".** The rule under 2 of "What decides"
counts "wrong: yes", and a row the owner did not look at for this
cannot be one. So the ends can be reached with nothing looked at. That
is left as it is, and named: beside any recommendation the report says
for how many of the rows sorted the answer was "yes", "no" and "not
looked", and a recommendation to ask an outside project says in its own
sentence how many receipts were looked at for what is wrong in them.

**The second run of fail-before.** The last point under "What this
step cannot show" spoke of the rule before Addendum 1. As Addendum 1
reads it, the second run is also made where fewer tests passed with the
change than there were. That count of tests that passed leaves out a
test that was skipped, so the second run can be made where no test
failed. It then costs time and changes nothing: the receipt is the
first run's.
