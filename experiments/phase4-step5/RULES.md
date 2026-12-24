# Phase 4, step 5: a second sort, of packages the tool has not seen

**DRAFT. Not in force until the owner approves it and the commit named under "The lock" is made.**

Written on 2026-12-25, before any pull request was chosen, any candidate
cloned, or any harness written. A rule that turns out wrong is said in
the report. What may still change after the lock, and until when, is
under "The lock".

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
parent. A pull request is left out, and the next one taken, if the files
that differ between the two are not the files GitHub lists, a renamed
file by both its names, or if the lines added and removed between them,
counted with renames detected as GitHub does, are not the totals GitHub
gives. Those left out are kept in a file with the reason, and are in no
denominator.

**Rank.** By the time of merging, latest first, and by number where two
are the same. In each package ranks 1 and 18 are the pilot and 2 to 17
the sample. With fewer than 18 the last one is the second of the pilot,
and the sample is what lies between.

**Order of the rows.** The three packages in turn, in the order above:
rank 2 of each, rank 3 of each, and so on. A package that has run out is
passed over. That is at most 48 rows.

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
  with a limit of 20 minutes: for each row whose first `fail-before.json`
  names a test as failing without the change, or where fewer tests passed
  with the change than there were. This is step 3's rule (its Addendum
  1), which asked for 13 of 22 rows there and gave the same bytes in 13
  of 13.
- `jq` is installed and git has a made-up name to commit with, since
  tests of a package that was screened ask for each.

## The outcome of a row

Exactly one of four:
- **O1.** A receipt, and both checks ended.
- **O2.** A receipt, which says that a check ran out of time.
- **O3.** No receipt: ended at 45 minutes.
- **O4.** No receipt: the script ended with status *n*, and its last
  line.

The owner sorts O1 and O2. O3 and O4 are "no receipt", and nobody sorts
them. A row that has an outcome is never run again. A row has none only
where the harness failed: no clone, stopped from outside, the machine
went down. It is then run again from nothing. Each such start is recorded
with its cause.

## When the run stops

Rows are run in order until the **tenth** receipt that lists at least one
small change that no test noticed, or until 48 rows have an outcome, or
the sample is used up, whichever is first.

A receipt **lists a change that no test noticed** if in its
`receipt.json` `withEachLineChanged.mutants.survived` and `notReached`
together are 1 or more. Nobody judges it. The receipt's words for it are
"No test noticed n of the m small changes listed".

The run does not stop for how it goes, nor for anything the owner has
said: the owner reads no receipt before it has stopped. After each row
the harness says, to the session, only its number, its outcome O1 to O4,
its seconds, and whether the run goes on. 48 rows at 45 and 20 minutes
are at most 52 hours. No row is added beyond 48, whatever comes out.

**The odds**, worked out beforehand, as a guide only, and as if rows were
independent. At step 3's share, 5 of 24 rows, 48 rows give ten such
receipts with a chance of 56%, and eight or more with 81%. In step 3's 11
rows that the tool was not built against the share was 0, so it may be
fewer.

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
**yes**, and what; **no**, so far as I looked; or **not looked**. A fault
that is in several receipts is "yes" in each where the owner finds it.
After the answers are committed the session may list others that have it,
as a count of its own, and changes no answer.

**Words.** The question of step 4's Z5: **clear**; **misleading**, and
which sentence; or **not read**, which is not "clear". Misleading is a
sentence that reads as if a test had passed, or as if the change were
covered or checked, where nothing was judged. It is also misleading if
what comes first gives another picture than what follows.

## The second half of Z5: the owner reads the forms

What a receipt says first has eight forms: some unnoticed; some listed
and none unnoticed; none could be determined; none listed; every line a
comment; no line in a source file; nothing judged; not run. The owner is
to have read each at least once, whatever fail-before says beside it.
The tool's unit tests hold the forms' words with fail-before noticing
and, but for the last, with it not run; that pairing is not asked of the
owner again.

For the forms no row shows, the sheet has a second part, filled in after
the sort is committed. The owner reads a receipt of a made package and
answers for the words alone; it is in no count of the sort. 6 of the 8
have such a receipt under `regression/expected/receipt/`. For the other
two, if no row shows them, the harness makes one with the frozen
`telltale receipt` from outputs of the two checks kept in the repository,
or the form stays unread.

**Pass:** every receipt answered for is "clear", and each form was read.
**Fail:** one is "misleading". **Unknown:** anything else, with the forms
not read named.

## A test that fails by chance (C5 of step 4)

- **A flake:** the second run of fail-before ended, and its `result`, or
  in its `tests` one of `failWithoutIt`, `withTheChange` and
  `passedWithTheChange`, is not the first's. Other bytes that differ are
  reported, and are no flake.
- **Unknown:** the second run was ended by its limit, says that its time
  ran out, or left no output. It is never "the same", and no flake.

At a flake the owner is told at once that C5 was seen in the wild, and
not in which row, since that would say something of a receipt before the
sort. So while the run goes on the owner is told nothing of how far it
is. The hour can still give a hint, and the report says when the owner
was told. The row is named once the answers are committed. The run goes
on, the receipt and its answers stay, and counts are given with and
without the rows that have a flake. What a flake does to the end is under
"What decides".

**Not seen by this:** a small change "caught" by a test that failed by
chance; a test that fails by chance the same way twice; and a row where
no second run was called for.

## The pilot

After the lock and before `sample.json`, two rows for each of the four
packages. It asks four things, each mechanical:
- **P1, on the machine.** At both heads `swift build --build-tests` and
  then `swift test` end with status 0 with Swift 6.4.2, each within 10
  minutes.
- **P2.** `checks.sh` ends with status 0 and a receipt within 20 minutes
  in both rows, and no check says that it ran out of time.
- **P3.** Neither check gives as its reason for judging nothing that the
  project does not build, or that its own tests fail or cannot be read,
  with nothing changed.
- **P4.** The harness does what these rules say: two rows run again give
  the same outcome, and a stand-in that does not end is ended at the
  limit. If it does not, the harness is put right and the whole pilot is
  made again. Nothing else is changed for it.

A change of comments alone, or one with nothing listed, starts no build
by the mutation tool, and so shows nothing of it. If neither row of a
package started one, ranks 19 to 24 are run as pilot rows too, one at a
time, until one does. If none does, that is said, and the package stays.

**The machine.** The Mac in the cloud comes first, for all four packages,
since heavy runs go there. In step 4 it had macOS 26.6.2 and the SDK of
Xcode 27.2, and the tests of `apple/swift-collections` did not load. The
pilot shows whether these do.
- If P1 fails there for two or more packages because a test bundle or a
  program does not load or start, the whole pilot is made again on the
  owner's Mac, if the owner says so, and the sample is run there. The
  sample is never split over two machines.
- Swift 6.4.2 is the release the workflow pins and the set in
  `regression/` was recorded with. If the machine has another, 6.4.2 is
  installed, or the pilot does not start.
- macOS 15, which the workflow's runner has, is **not** shown by either
  machine. The manifests of the five packages that passed the screening
  ask for macOS 12, 13 or 14, or say nothing, and that is all that is
  known.

**The packages.** If P1, P2 or P3 fails for one primary package, the
backup takes its place in the order. If a second fails, nothing is run
and it goes back to the owner.

Pilot rows are not sorted and are in no count. The session is shown P1 to
P4 as pass or fail, with seconds. Whether a pilot's receipt lists an
unnoticed change is not printed and not looked at, and no package is
changed for it.

## What must hold

Each is pass, fail or unknown. If one of T1 to T8 is a fail or unknown,
"What decides" ends at 1. T9 is reported and does not decide.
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
- **T7.** The sheet as the harness makes it says nothing of what a
  receipt shows, and carries no title and no author.
- **T8.** Every receipt has the owner's three answers, committed before
  any reading by a model. Without all three the sort is incomplete.
- **T9.** The harness's own test passes. An outside review of the harness
  was made before the pilot, and each of its findings answered.

## What decides

In this order; the first that holds is the end.
1. **T1 to T8 do not all pass.** The report gives counts and recommends
   nothing.
2. **K is under 8 when the run stops.** Too few to say. No outside
   project is asked yet. The report says how rarely the check had
   something to say, K of N, and that is what the next step is about.
3. **"Wrong: yes" in a quarter or more of the K, or of all receipts
   sorted.** Not yet. The next step is what was found wrong. The second
   of the two is the one place where another whole than N or K is used.
   It can hold a go back, and never gives one.
4. **"Act" in fewer than half of the K, or in receipts of one package
   only.** Not yet. In the first case the next step is about the largest
   of "nothing", "lean" and "unreadable" in the K, both named where two
   are equal. In the second it is a sort of other packages.
5. **Otherwise, go.** The report recommends asking an outside project,
   with (a) and (b) in the same sentence, and with how many receipts were
   looked at for what is wrong.

"Lean" does not count for the go: a receipt that lists what no test
noticed is worth something if it is acted on.

**A flake in any row** makes C5 the next step, whatever the end, and the
end is given beside it. **If Z5 fails,** a go waits until the words are
put right. With neither, a go still does not take back what step 4 says,
that C5 is to be dealt with before an outside project is asked; the
report then says in how many second runs no flake was seen.

Whatever the report says, the owner decides. The numbers ten, eight, 48,
a quarter and a half are choices, and follow from nothing measured. As a
guide: with K at ten, an owner who would act on 3 of 10 such receipts
gives a go with a chance of 15%, and one who would on 6 of 10 with 83%.
That leaves the condition on two packages out.

## What is reported, whatever comes out

- Every row in one table, and none dropped; the seconds of each, and how
  many took more than 446, step 3's bound for a runner.
- Every O2, O3 and O4 with its reason; every row where nothing was built;
  every start with no outcome; every second run: the same, a flake or
  unknown.
- How many pull requests head and base left out, for each package; every
  run of the pilot, a repeated one too, and every package replaced.
- Every answer of the owner with its note; the counts without each
  package in turn.
- Every expectation that did not pass, every rule that proved wrong, and
  every change to the harness after its review.

Nothing favourable is said without its denominator.

## The lock

1. The owner approves this file, the packages and the template, or
   changes them. Changes are made here, before anything is run.
2. **The lock** is one commit. It takes out the DRAFT line and adds
   `lock.json`: the date, the SHA-256 of `RULES.md`, `SCREENING.md` and
   `SORT_SHEET_TEMPLATE.md`, the two tools' commits, and the packages in
   order.
3. The harness is made from step 3's `replay.py`, tested, and reviewed
   from outside.
4. GitHub is asked, the pilot is run, and `sample.json` is committed.
5. The rows are run.
6. The harness makes `sheet.md` from the template, and the owner sorts.
7. The counts and the report.

After 2 the three files stay as they are, byte for byte. Only an addendum
with a date, in a file of its own, `ADDENDA.md`, changes a rule, only
before the first row is run, and never a number under "What decides" or
"When the run stops". After the first row nothing changes. The step is
merged with a merge commit and not squashed: the order of the commits is
the record.

## What this cannot show, known beforehand

- One reader, who built the tool, knows this rule and what number makes a
  go, and maintains none of the packages. The pull requests are read
  after they were merged.
- At most ten receipts decide, of three packages. Half of ten is a coarse
  measure.
- The packages are chosen by size and activity, are pure Swift, and have
  tests that run by plain `swift test`. The machine is not a runner.
- A flake can go unseen, as said under C5.
