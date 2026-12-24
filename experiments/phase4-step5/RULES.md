# Phase 4, step 5: a second sort, of packages the tool has not seen

**DRAFT. Not in force until the owner approves it and the commit named under "The lock" is made.**

Written on 2026-12-25, before any pull request was chosen, any candidate
cloned, or any harness written. A rule that turns out wrong is said in
the report. Until the lock it may be changed here, and after it nothing
is.

## Why

Step 3 (`experiments/phase4-step3/REPORT.md`) gave act 3, lean 3, nothing
16 and no receipt 2, of 24. All 3 "act" are in rows the tool was built
against. In the 11 rows it was not built against, 0 receipts listed a
change that no test noticed. The owner acted only on receipts that listed
one: 3 of 5 such, and 0 of the other 17. Step 4 changed what a receipt
says first, and ends early where there is nothing to judge. It does not
show that a reviewer acts more often.

The question here: **when a receipt of a package the tool has not seen
lists a change that no test noticed, does the owner do something because
of it?**

## What step 3 taught

| Seen in step 3 | The rule here |
|---|---|
| 13 of 24 rows were ones the tool was built against | The packages are chosen by `SCREENING.md` |
| 2 rows without a receipt, and about 15 minutes or more for a row of `apple/swift-collections` | Bounds on a package's size, a pilot, a deadline |
| Few receipts had something to say | Rows are run until ten have, with a cap |
| Which rows count took two addenda to settle | Every row that is run counts |
| Two tables of answers were mixed up, and a model had read the receipts | The owner writes into one file, and no model reads a receipt before that is committed |
| The second half of step 4's Z5 was never recorded | A question on it for each receipt |
| In step 4 the tests of `apple/swift-collections` did not load on the other machine, for want of `_swift_dereferenceBorrow` | The pilot decides the machine |
| A rebase merge could pass the rule on files, and the line totals were compared outside the rule | The line totals are part of the rule |

## The tool is frozen

- The tool is commit `2426005eea1c86e87934f548d95c57b2de2a7332`. Nothing
  under `Package.swift`, `Sources/`, `Tests/`, `action/`, `.github/` or
  `regression/` differs from it at the lock, at the first row and at the
  end.
- telltale is built in release from that commit. The mutation tool is at
  the pinned `29ed9407`.
- The harness records the SHA-256 of both programs, `swift --version`,
  the version of macOS, and the machine's kind, never its name.
- A fault of the tool that is found during the run is reported and not
  fixed. The run goes on, and the row's outcome stands.

## The packages

By `SCREENING.md`, in its order:
- **Primary:** `ldomaradzki/xcsift`, `apple/swift-log`, `nmdias/FeedKit`.
- **Backup:** `jamesrochabrun/SwiftOpenAI`.

The owner approves them, and says beforehand whether they have ever
contributed to one, maintain it or know its code. One they have is left
out, the backup takes its place, `tuist/XcodeProj`, the last that passed
the screening, becomes the backup, and only that is written down.

The exclusion list is F1 of `SCREENING.md`, in full there: the packages
sampled or named here before, what is upstream of the tool, the mutation
tools and what the pinned one depends on or was tried on, and every
repository `PLAN.md` links to. After the lock no package is changed,
added or taken out but by the rule of the pilot.

## The sample

**Eligible** is a pull request merged into the default branch from
2025-06-08T00:00:00Z on and before 2026-12-25T00:00:00Z, with 1 to 10
changed files as GitHub lists them, at least one of them under `Sources/`
with a name ending in `.swift`. Nothing is asked about tests, title,
author, label, size in lines, or whether the change is of comments alone:
such a row is a row.

**Head and base.** The head is the merge commit and the base its first
parent. A pull request is left out, and the next one taken, for one of
two reasons, each counted apart:
- *Not the same change.* The files that differ between the two, by `git
  diff --no-renames --name-only`, are not the files GitHub lists, a
  renamed file by both its names. Or the lines added and removed between
  them, by `git diff --no-ext-diff --no-textconv -M50% --numstat` with a
  binary file as none, are not the two totals GitHub gives.
- *Could not be compared.* GitHub gives no merge commit, the commit or
  its parent is not in the clone, or GitHub's list of files is shorter
  than its count.

Those left out are kept in a file with the reason, and are in no
denominator. A package with fewer than 18 that remain fails the pilot.

**Rank.** By the time of merging, latest first, and where two are the
same the higher number first. In each package ranks 1 and 18 are the
pilot and 2 to 17 the sample.

**Order of the rows.** The three packages in turn, in the order above:
rank 2 of each, rank 3 of each, and so on. That is 48 rows.

**Made by the harness.** GitHub is asked once, after the lock, for all
four packages. Its answers are kept, trimmed to the fields the rule
reads, so that the rule can be applied again from them and the clones,
with no network. The harness makes the list, and nobody looks at a pull
request to choose it. `sample.json` is committed after the pilot and
before the first row, and is not changed.

**Not random.** Latest first is what step 3 did, needs no seed, and lets
nobody choose. What it costs: recent changes of one kind may stand
together.

## What is run for each row

- One row at a time, in a new clone, with four jobs (`TELLTALE_JOBS=4`).
- `action/checks.sh` of the frozen commit, with both checks and no test
  arguments.
- `TELLTALE_DEADLINE` is 41 minutes after the script starts. At 45
  minutes, a job's limit, the harness ends the script and everything it
  started. The workflow counts the same two from its job's start, so
  there the setup is within them.
- **Fail-before a second time**, alone, in a new clone and work folder,
  with a time limit of 20 minutes: for each row whose first
  `fail-before.json` names a test as failing without the change, or where
  fewer tests passed with the change than there were. This is step 3's
  rule (its Addendum 1), which asked for 13 of 22 rows there and gave the
  same bytes in 13 of 13.
- `jq` is installed and git has a made-up name to commit with, since
  tests of a package that was screened ask for each.

## The outcome of a row

Exactly one of five:
- **O1.** A receipt, and both checks ended.
- **O2.** A receipt, which says that a check ran out of time.
- **O3.** No receipt: ended at 45 minutes.
- **O4.** No receipt: the script ended with status *n*, and its last
  line.
- **O5.** No receipt: the harness failed in three starts, with the cause
  of each.

The owner sorts O1 and O2. O3 to O5 are "no receipt", and nobody sorts
them. A row that has an outcome is never run again. The harness fails
where there is no clone, the run is stopped from outside, or the machine
goes down. The row is then started again from nothing, three times at
most in all, and each start is recorded with its cause.

The outcome and its files are written to the disk before the second run
of fail-before starts. If the harness fails in that second run, it alone
is started again, three times at most in all, and is then "unknown".

## When the run stops

Rows are run in order until the **tenth** receipt that lists at least one
small change that no test noticed, or until all 48 rows have an outcome.
If the tenth is row 48, the run stopped at the tenth.

A receipt **lists a change that no test noticed** if in its
`receipt.json` `withEachLineChanged.mutants.survived` and `notReached`
together are 1 or more. Nobody judges it. The receipt's words for it are
"No test noticed n of the m small changes listed".

The run does not stop for how it goes, nor for anything the owner has
said: the owner reads no receipt before it has stopped. The harness
writes each row's number, outcome and seconds to a log, which the session
opens only if the harness fails. To the session it says only that it
runs, that C5 was seen, that it failed, or that it has stopped and after
how many rows. No row is added beyond 48, whatever comes out. The limits
of the commands alone come to 52 hours at most, 48 times 45 and 20
minutes. Clones and starts made again come on top.

**The odds**, worked out beforehand, as a guide only, and as if rows were
independent. At step 3's share, 5 of 24 rows, 48 rows give at least ten
such receipts with a chance of 56%, and at least eight with 81%. In step
3's 11 rows that the tool was not built against the share was 0, so it
may be fewer.

## The two denominators

- **(a) N, the rows attempted:** every row with an outcome, with a
  receipt or without.
- **(b) K, the receipts that list a change no test noticed,** by the test
  above.

Every count in the report says which it is of. One table has both, for
act, lean, nothing, unreadable and "wrong: yes", and "no receipt" of N,
and there is the same for each package.

**(b) governs.** What is to be decided is what a receipt is worth when it
says something. (a) is given in the same sentence as the decision, says
how often that is, and decides nothing. Where the run stops at the tenth,
its last row is always one of the K, so K of N is a little high, and
(K-1) of (N-1) is given beside it. Step 3's own rule, act and lean
together at half of all rows, is worked out over (a) too, for comparison,
and decides nothing.

## The sorting

**The owner alone sorts.** No model sorts a receipt, proposes an answer
or sums one up. Before the owner's answers are committed no model reads a
receipt or an output of a row, and the session says nothing of what one
shows. The harness reads `receipt.json` for the counts and prints none of
them. A model's reading made afterwards is kept as that and counted
nowhere.

The owner sorts every receipt, O1 and O2, in the sheet's order, with the
pull request open beside it. The answers are written into the sheet
(`SORT_SHEET_TEMPLATE.md`), not into a message. The session copies them
into `sort.json` unchanged, and asks where one is missing or unclear. The
owner may stop and go on another day.

Three answers for each receipt, as the pull request's reviewer.

**Do.** What I would do with it:
- **act**: because of the receipt I would do at least one thing I would
  not have done from the diff and a passing run of the tests: ask for a
  test, ask the author about a line, or read a line more closely. It
  needs the line or the sentence, and what I would do.
- **lean**: nothing in it to act on, and because of what it says I would
  read less of the change than without it, and would believe it.
- **nothing**: it would not change what I do or what I read.
- **unreadable**: I could not tell what it says about this change, or
  would not read it at its length.

**Wrong.** Whether something in it is false or points the wrong way:
**yes**, and what; **no**, so far as I looked; or **not looked**, which
is not "no". A fault that is in several receipts is "yes" in each where
the owner finds it. After the answers are committed the session may list
others that have it, as a count of its own, and changes no answer.

**Words.** The question of step 4's Z5: **clear**; **misleading**, and
which sentence; or **not read**, which is not "clear". Misleading is a
sentence that reads as if a test had passed, or as if the change were
covered or checked, where nothing was judged. It is also misleading if
what comes first gives another picture than what follows.

## The second half of Z5: the owner reads the forms

What a receipt says first has eight forms: some unnoticed; some listed
and none unnoticed; none could be determined; none listed; every line a
comment; no line in a source file; nothing judged; not run. The owner is
to have read each at least once, whatever fail-before says beside it. The
tool's unit tests hold the forms' words with fail-before noticing and,
but for the last, with it not run; that pairing is not asked of the owner
again.

A form is read when the owner's answer for the words of a receipt that
has it is "clear" or "misleading". For the forms no answer covers, a
second sheet, `sheet-forms.md`, is made after the answers are committed.
The owner reads a receipt of a made package there and answers for the
words alone; it is in no count of the sort. 6 of the 8 have such a
receipt under `regression/expected/receipt/`. The other two are made with
the frozen `telltale receipt --mutants` from kept outputs under
`regression/expected/mutants/`: `sorted-otherwise` for "none could be
determined" and `unchanged-line` for "none listed".

**Fail:** any answer for the words, in either sheet, is "misleading".
**Pass:** every receipt sorted is "clear", and all eight forms are read.
**Unknown:** anything else, with the forms not read named.

## A test that fails by chance (C5 of step 4)

The two outputs of fail-before are compared for each row that had a
second run. One of four, the first that holds:
- **Unknown:** the first or the second is missing, cannot be read, or
  says that its time ran out; or the second run was ended by its limit.
  It is never "the same".
- **A flake:** the tests differ. Either `result` is `testsNotice` or
  `noTestNotices` in both outputs, and it, or in `tests` one of
  `failWithoutIt`, `withTheChange` and `passedWithTheChange`, is not the
  same in both. Or, whatever `result` is, `withTheChange` is the same in
  both and above 0, and `passedWithTheChange` is not.
- **A disagreement:** `result` or `tests` differs otherwise, as where one
  run did not build. That is not shown to be a test that fails by chance,
  and is not called one.
- **The same:** neither differs. Other bytes that differ are reported.

**The owner is told at once** that C5 was seen in the wild, at the first
flake and at each later one. That is the one exception to what is kept
from the owner before the sort, and what was asked for when this step was
set. The row is not named until the answers are committed, and neither
the owner nor the session is told how far the run is. The hour can still
give a hint, most of all early on, and the report says when the owner was
told. The run goes on, the receipt and its answers stay, and counts are
given with and without the rows that have a flake.

**Not seen by this:** a small change "caught" by a test that failed by
chance; a test that fails by chance the same way twice; and a row where
no second run was called for.

## The pilot

After the lock and before `sample.json`: ranks 1 and 18 of each of the
four packages. Four gates, each mechanical. P1 to P3 are of a package,
and it passes them if each of its pilot rows does:
- **P1.** At the head `swift build --build-tests` and then `swift test`
  end with status 0 with Swift 6.4.2, each within 10 minutes.
- **P2.** `checks.sh` ends with status 0 and a receipt within 20 minutes,
  and no check says that it ran out of time.
- **P3.** Neither check gives as its reason for judging nothing that the
  project does not build, or that its own tests fail or cannot be read,
  with nothing changed.
- **P4, of the harness.** On the machine of the sample its own test
  passes, in which a stand-in that does not end is ended at the limit
  with all it started.

**More rows of a package.** A change of comments alone, or one with
nothing listed, starts no build by the mutation tool, and so shows
nothing of it. If neither row of a package started one, ranks 19 to 24,
as far as there are any, are run too, one at a time, until one does. P1
to P3 hold for them as well. If none starts one, that is said, and the
package stays.

**Run twice.** Rank 1 of the first two packages is run a second time. The
report says whether the outcome and the tool's outputs were the same. It
is no gate: where the tool gives two answers, that is a finding about the
tool and not a fault of the harness.

**Which packages.** The first three that pass, in the order: primary one,
two and three, then the backup. If fewer than three pass, no sample is
made and no row is run. The step ends there under this lock, with the
pilot reported, and it goes back to the owner.

**If P4 fails,** the harness is put right and the whole pilot is made
again, three pilots at most in all. After the third the step ends in the
same way. A pilot row the harness fails in is started again as a row is.

**The machine.** The Mac in the cloud comes first, for all four packages,
since heavy runs go there. In step 4 it had macOS 26.6.2 and the SDK of
Xcode 27.2, and the tests of `apple/swift-collections` did not load. The
pilot shows whether these do.
- If P1 fails there for two or more packages because a test bundle or a
  program does not load or start, the owner is asked whether the pilot is
  made again on the owner's Mac. If so, all of it is, that pilot alone
  decides, and the sample is run there. If not, the step ends as above.
  The sample is never split over two machines.
- Swift 6.4.2 is the release the workflow pins and the set in
  `regression/` was recorded with. If the machine has another, 6.4.2 is
  installed, or the pilot does not start.
- macOS 15, which the workflow's runner has, is **not** shown by either
  machine. The manifests of the five packages that passed the screening
  ask for macOS 12, 13 or 14, or say nothing, and that is all that is
  known.

Pilot rows are not sorted and are in no count. The session is shown P1 to
P4 as pass or fail, with seconds. Whether a pilot's receipt lists an
unnoticed change is not printed and not looked at, and no package is
changed for it.

## What must hold

Each is pass, fail or unknown. If one of T1 to T9 is a fail or unknown,
"What decides" ends at 1. T10 is reported and does not decide.
- **T1.** The sample is the rule's, applied again to the kept answers and
  the clones with no network. It was committed before the first commit
  that holds a row.
- **T2.** Every row up to the stop has exactly one outcome, in order,
  none left out, and the stop is the rule's.
- **T3.** The tool is the frozen one, and the two checksums are the same
  in every row.
- **T4.** The mutation tool is at the pinned commit.
- **T5.** One machine and one Swift.
- **T6.** Nothing private in what is kept, and no person.
- **T7.** The sheet as the owner is given it says nothing of what a
  receipt shows, and carries no title and no author. The forms and the
  tallies are added only after the answers are committed.
- **T8.** Every receipt has the owner's three answers, committed before
  any reading by a model. Without all three the sort is incomplete.
- **T9.** No rule was departed from. A departure, with its date and
  reason, is written in `ADDENDA.md`.
- **T10.** The harness's own test passes. An outside review of the
  harness was made before the pilot, and each of its findings answered.

## What decides

In this order; the first that holds is the end.
1. **T1 to T9 do not all pass,** an unfinished sort among them. The
   report gives counts and recommends nothing.
2. **K is under 8.** Too few to say. No outside project is asked yet. The
   report says how rarely the check had something to say, K of N, and
   that is what the next step is about.
3. **Something is wrong, or was not looked at.** "Wrong: yes" and "not
   looked" together are a quarter or more of the K, or "wrong: yes" is a
   quarter or more of all receipts sorted. Not yet. Where "yes" alone
   reaches a quarter the next step is what was found wrong; otherwise it
   is to look at those that were not looked at. All receipts sorted, O1
   and O2, is the one whole used here that is neither N nor K. It can
   hold a go back, and never gives one.
4. **"Act" is fewer than half of the K.** Not yet. The next step is about
   the largest of "nothing", "lean" and "unreadable" in the K, or about
   each of those that are equally large.
5. **The "act" among the K are all of one package.** Not yet. The next
   step is a sort of other packages.
6. **Otherwise, go.** The report recommends asking an outside project,
   with (a) and (b) in the same sentence, and with how many receipts were
   looked at for what is wrong.

In 4 and 5 only an "act" on a receipt that is one of the K counts. An
"act" on another receipt is in (a), and decides nothing. "Lean" does not
count for the go: a receipt that lists what no test noticed is worth
something if it is acted on.

**Beside the end,** two things are given each for itself, whatever the
end is:
- **C5.** With a flake in any row, C5 is the next step before all others.
  With a disagreement and no flake, what made the two runs differ is
  looked into first. With neither, the report says in how many second
  runs. A go does not take back what step 4 says, that C5 is to be dealt
  with before an outside project is asked.
- **Z5.** If it fails, the words are put right before an outside project
  is asked. If it is unknown, the report says what was not read.

Whatever the report says, the owner decides. The numbers ten, eight, 48,
a quarter and a half are choices, and follow from nothing measured. As a
guide: with K at ten, an owner who would act on 3 of 10 such receipts
acts on at least five with a chance of 15%, and one who would on 6 of 10
with 83%. That is of the half in 4 alone, and not of the other
conditions.

## What is reported, whatever comes out

- Every row in one table, and none dropped; the seconds of each script,
  and how many took more than 446, step 3's bound for a runner, without
  the second run of fail-before.
- Every O2 to O5 with its reason; every row where nothing was built;
  every start with no outcome; every second run: the same, a flake, a
  disagreement or unknown.
- How many pull requests head and base left out, for each package; every
  run of the pilot, a repeated one too, and every package replaced.
- Every answer of the owner with its note; the counts without each
  package in turn.
- Every departure from a rule, every expectation that did not pass, every
  rule that proved wrong, and every change to the harness after its
  review.

Nothing favourable is said without its denominator.

## The lock

1. The owner approves this file, the packages and the template, or
   changes them. Changes are made here, before anything is run.
2. **The lock** is one commit. It takes out the DRAFT line and adds
   `lock.json`: the date, the SHA-256 of each file of this folder that is
   there by then, the two tools' commits, and the packages in order.
3. The harness is made from step 3's `replay.py`, tested, and reviewed
   from outside.
4. GitHub is asked, the pilot is run, and `sample.json` is committed.
5. The rows are run.
6. The harness makes `sheet.md` from the first parts of the template, and
   the owner sorts. The answers are committed. Then come the forms and
   the tallies.
7. The counts and the report.

After 2 those files stay as they are, byte for byte, and no rule changes.
Where a rule is departed from, `ADDENDA.md` says so with the date and the
reason, and T9 fails. Where a rule leaves something open that nobody saw,
`ADDENDA.md` says what was done, and T9 is unknown. If the owner wants
other rules after the lock, that is a new step with a new lock. It takes
none of the pull requests this one ran, and this one is reported as it
stands. The step is merged with a merge commit and not squashed: the
order of the commits is the record.

## What this cannot show, known beforehand

- One reader, who built the tool, knows this rule and what number makes a
  go, and maintains none of the packages. A sheet with fewer than 48 rows
  tells the reader that there are ten of the K and that the last row is
  one. A receipt's first line says whether it is one of them in any case,
  so this cannot be kept from a reader. The pull requests are read after
  they were merged.
- At most ten receipts decide, of three packages. Half of ten is a coarse
  measure.
- The packages are chosen by size and activity, have only Swift in their
  own sources, and by their own files run their tests with plain `swift
  test`. The machine is not a runner.
- A flake can go unseen, as said under C5.
