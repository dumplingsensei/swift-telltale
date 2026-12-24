# Phase 4, step 4: less where there is nothing to judge, and where the time goes

Done on 2026-12-24, but for what is named as open below. What was to be
built and what would decide was written in `ACCEPTANCE.md` before the
code, and so was each of its eight addenda before what it describes was
built or put right. The step is merged. What it left of the receipt is
put right on a branch of its own, the close-out, which is merged too
and has a section of its own below.

Unlike steps 2 and 3, this step keeps no records of its runs beside the
report. The numbers of the runs on this machine are as the commands
printed them. Those of the runs on another machine are as they were told
to this session. The logs of one of them, at `a2e3f28`, were handed to it
too, and read. What that machine wrote is not in the repository.

## Result

**Four parts are built and merged, and the fifth, the speed on a large
package, is not decided.** A change with nothing to judge ends before
any build, the receipt leads with what no test noticed, a check that
runs out of time ends in a receipt, and a removed call of several lines
is shown with the line it starts on. At the head of pull request 19 the
whole set of `regression/` was 84 of 84 as expected, on the other
machine. In the measurement that was to decide on two ideas for speed no
run of the tests ended, so by the rule neither is built.

**It does not show that a reviewer acts more often,** and it was not
expected to: `ACCEPTANCE.md` said so beforehand.

**For the close-out no run of the whole set gave 84 of 84.** Two were
made on the other machine. Each gave 83 of 84, and the case that was not
as expected was not the same one. At `a2e3f28` one case differed, the
one that runs the tool's own tests: a test this branch had added failed,
since a time limit of 10 seconds in it came too early. That test and one
more of its kind were then put right. At `17a1461` no case differed and
one is unknown, `commands/phase3-step9-accept`, since `sandbox-exec`
could not be used there that time. The owner chose to open the pull
request with both runs written down as they are.

| | Expectation | Verdict | What was seen |
|---|---|---|---|
| Z1 | By git and the package's description, rows 14, 17 and 22 are of comments alone, and no other | pass | 25 of 25 on 2026-12-23: the 24 rows, and that 24 rows are kept (`accept.py z1`) |
| Z2 | What only looks like comments alone, or like an empty list, is not taken for it | pass, but for one wording | A2: 4 of 4, each a case of the set. A1: 8 kinds of change, judged for each check in the unit tests, are 16 answers, and 15 of 16 are "not of comments alone". The 16th is below |
| Z3 | No build and no run of the tests where there is nothing to judge, by the commands started | pass | 13 of 13 cases of the set where nothing is to be built started no such command, and 8 of 8 where something is did (`builds` in `regression/run.py`) |
| Z4 | The 22 receipts made again: the first unnoticed line within 10 lines, none longer, the other outputs the same bytes | pass at the end | a: 5 of 5, b: 22 of 22, c: 22 of 22. b failed twice on the way, and the words gave way each time (Addendum 5, item 7; Addendum 7) |
| Z5 | Nothing reads as if a test had passed where nothing was judged; the owner reads the forms | first half pass, second half not recorded | The unit tests hold 21 forms of the receipt word for word, with fail-before noticing and, but for the form of a check not run, with it not run. The owner merged the step. No record was found of the owner reading the receipt's wordings |
| Z6 | Every command of `profile.py`'s stages ended, and its model holds | **not met** | 10 of 22 commands ended, and no run of the tests among them. The model could not be checked |
| Z7 | A receipt with the reason when time runs out | pass | 7 of 7 |
| Z8 | The logs of a run that succeeds are kept | first half pass, second half **unknown** | `checks.sh` leaves them: 6 of 6. On GitHub it is not seen yet: pull request 20, the first after the merge, ran nothing |
| Z9 | 29 of 29 removed calls found, 7 with an earlier start, and no other expected file of `mutants` changes | pass, but for its last sentence | `accept.py z9`: 4 of 4. The last sentence was wrong: `mutants/resumed` changed, as C3 asks (Addendum 3) |
| Z10 | Nothing else changes: the whole set at the starting commit and after each change | pass for pull request 19, **not shown for the close-out**; not run after each change | At the start 60 of 61 and 1 unknown; at `d97bda8` 84 of 84; at `c7bf50d`, the head of pull request 19, 84 of 84. For the close-out two runs, 83 of 84 each: 1 differs and 0 unknown at `a2e3f28`, 0 differ and 1 unknown at `17a1461` |
| Z11 | Nothing private | pass | The scan below |
| Z12 | The limit on the kept logs | pass | 5 of 5 |

**The 16th answer of Z2.** Z2 asks that a comment beside a changed
resource not be taken for comments alone by either check. For
fail-before it is not. For `telltale mutants` it is, and rightly by A1,
which asks about the files a check would look at: that check looks at
lines of source files only, and there each one is a comment. Z2 did not
say so. In the set the change is `comment-beside-resource`, in which
fail-before builds and the other check does not.

Five of the eight kinds are in the set too, as four packages that each
check is run on. The other three, a `//` line inside `/* */`, a comment
above a `#line` and a bare carriage return, are in the unit tests alone
(`Tests/TelltaleCoreTests/CommentsAloneTests.swift`).

## What was built

Pull request 19,
https://github.com/dumplingsensei/swift-telltale/pull/19: 26 commits,
104 files, 8,920 lines added and 592 removed, head `c7bf50d`, merged on
2026-12-24 as `48aa095`. No check ran on it on GitHub, since the message
of every commit has `[skip ci]`. Decisions 37 to 40 in `PLAN.md` are the
owner's on this step. By the owner's word the four parts were built one
after the other on one branch, and not as a pull request each.

- **The early end** (A1, A2; `cf8dcf4`). Both checks end before any
  build where the change alters the files they would look at in blank
  and `//` lines alone. `telltale mutants` asks the mutation tool for
  its list first, and ends there if it holds nothing on a changed line.
  The outputs say that nothing was built and no test was run.
- **The receipt's order** (A3, C4; `6c2938a`). It leads with the changes
  no test noticed, or with why there is nothing to say, and the counts
  come below. Where tests fail without the change, it says that what was
  undone was undone together, and so is of the change as a whole.
- **One deadline, and the logs** (C1, C2; `293f1a7`). Both checks take
  `--time-limit`. Fail-before runs first and the other has what is left
  of 41 of the job's 45 minutes. The logs are kept of a run that
  succeeds too, 500 files at most, the last 5 MB of each and 100 MB in
  all.
- **The line a removed call starts on** (C3; `0e55cc2`, `30c6a73`). It
  is read from the source, by an exact match, and given as `startsOn`
  in `mutants.json` and `receipt.json` and as "lines 167 to 178" in the
  receipt.
- **The set of checks** went from 61 to 84 cases: 6 more of fail-before,
  14 of `telltale mutants` and 3 receipts.
- **`accept.py`** has Z1, Z4, Z7, Z8, Z9 and Z12, and **`profile.py`**
  the measurement of part B.

What the early end saves was worked out beforehand from the seconds step
3 kept, and not measured: at most 3,058 of 13,465 (23%), before what the
listing itself takes.

## On the other machine

A macOS machine in the cloud that can read the repository and not write
to it.

**At the starting commit** (`7d858c5`, run
`bc-bceb124d-c024-565e-9750-3603b907374c`), before any code:

- The set, then of 61 cases: 60 as expected, 0 that differ, 1 unknown.
  The one is `commands/phase3-step9-accept`, in whose check K4
  `sandbox-exec` was ended by signal 9. Why is not known. The same case
  was as expected at `d97bda8`, `c7bf50d` and `a2e3f28`, and is unknown
  again at `17a1461`, again by that signal.
- The unit tests: 168 of 168 passed.
- `profile.py`: 10 of 22 commands ended. The builds and the lists did.
  No run of the tests did: the 12 test bundles of
  `apple/swift-collections` did not load for want of the symbol
  `_swift_dereferenceBorrow`, on macOS 26.6.2 with the SDK of Xcode
  27.2.

The 22 are the 19 commands of the seven stages, which Z6 counts, and 3
that build the tools and clone the package. By the script's list, the 12
that did not end are the 12 that run tests, which leaves 7 of Z6's 19
ended. That split is worked out here and was not told.

So Z6 is not met, and I3, four test processes in fail-before, and I4,
four workers in the mutation tool, are unknown. By the rule neither is
built, and they wait for a machine that runs macOS 27 (decision 40).
The five ideas that were to be reported and not decided, I1, I2, I5, I6
and I7, have no number either. The seconds of the ten commands that
ended were not told to this session, so none is given.

**At `d97bda8`**, after the four parts and the review of their
correctness: 84 of 84, with Z4, Z7 and Z8 as expected.

**At `c7bf50d`**, the head that was merged (run
`bc-008bce96-23a9-598a-86e4-8096328f79fb`), on macOS 26.6.2 (25G83)
with Xcode 27.2 and Swift 6.4.2:

| Command | Seen |
|---|---|
| `swift build -j 4` | passed |
| `swift test -j 4` | 236 of 236 passed, in 25 suites; 0 failed, 0 skipped |
| `regression/run.py run --tool …` | 84 of 84 as expected, 0 differ, 0 unknown |
| `accept.py z4` | 4 of 4 |
| `accept.py z7` | 7 of 7 |
| `accept.py z8` | 6 of 6 |
| `accept.py z12` | 5 of 5 |

**At `a2e3f28` and at `17a1461`**, the close-out, there are two more
runs, whose results are in the section on the close-out. The 84 cases
took 1,058.1 and 1,054.4 seconds in them, about 17 and a half minutes.

## The reviews from outside

**The plan and `profile.py`, before anything was built.** An outside
review made 17 findings, which were taken into the plan. Those edits
were not reviewed again.

**The correctness of the four parts.** An outside review, made twice.
The first was cut short by the reviewing service and left 1 finding. The
second was asked about correctness alone and made 8. Addendum 3 has what
they changed, most of it words of the receipt that said more than is
known. Two findings changed no code: a command that ends by itself
within 50 ms of the limit keeps its result, which is whole and true; and
the start of a removed call is looked for with white space left out
inside strings too, which cannot move the line that is found.

**What a pull request from a fork can do to the four parts.** An outside
review of its own, by another reviewer, on `d97bda8`. It found nothing
that gives a fork a token that can write, a secret, or code run in the
workflow with rights to write. It made eight findings, 1 medium, 5 low
and 2 informational:

| | Severity | Finding | What was done (items of Addendum 4) |
|---|---|---|---|
| F1 | medium | The escaping of recorded text in code spans was to be hardened | Long runs of backticks are shortened, so that the fence stays short (item 2) |
| F2 | low | The first line could say that every changed line is a comment while a manifest, a test or a C file changed too | The receipt says which lines it counts, and names what was kept (item 1) |
| F3 | low | A `// muter:disable` in the source leaves code out of the list, and the receipt did not say so | Left then, and put right in the close-out |
| F4 | low | A path given to git for a file of a commit could be read as a pattern | It is literal (item 3) |
| F5 | low | The kept logs had no limit | They have one (item 4) |
| F6 | low | `checks.sh` could print the name of a file | It prints none (item 5) |
| F7 | informational | Outputs that contradict themselves were taken | They are refused (item 6) |
| F8 | informational | The receipt's first list could take the room of what follows | It leaves room, and counts what it leaves out (item 7) |

**What was changed for those findings.** One more outside review, by a
third reviewer, in three rounds:

1. Six findings, 2 of them blocking, both on F2: a manifest could still
   go unnamed, and "Swift source files" was said of too much. One, on
   how git's diff is read, was older than this step. Five were put right
   and 1 was declined with its reason: the test arguments shown have no
   limit, and come from the base branch's configuration (Addendum 5,
   items 1 to 6).
2. Those were closed, and 1 new finding blocked: that lines only removed
   and files that are not Swift are not counted was said nowhere. Put
   right (item 8).
3. Nothing blocks. Two sentences of the record were made exact.

So F2 took three rounds to close.

## The close-out

On the branch `phase4-step4-closeout`, from `48aa095`, for the two
things the merged step left. Its rules are Addenda 6 to 8. It is pull
request 20, https://github.com/dumplingsensei/swift-telltale/pull/20: 15
commits, head `98fdc63`, squash-merged into `main` on 2026-12-24 at
18:24 (UTC+8) as `d1524205f84fd9fd355fab04469725d33d773fcf`. The owner
chose to open it before any run of the whole set gave 84 of 84, and no
such run is recorded since. No check ran on it on GitHub.

The files at `d152420` are the same as at `98fdc63`. The 15 commits of
the branch, of which this report names some, are not in the history of
`main`. The branch `phase4-step4-closeout` is kept, and has them.

**1. A comment that tells the mutation tool to leave code out is said**
(`14f4a3c`, `f5d6817`; F3 above). Each line that holds the text
`muter:disable`, in a file whose changed lines are counted, is in
`mutants.json` and `receipt.json` as `muterDisable`. At the end of what
comes first, the receipt says:

> **Small changes may be missing:** `muter:disable` is at
> `Sources/Lib/Lib.swift:3`. A comment that starts with it tells the
> mutation tool to list no small change for some of the code in its
> file.

The words in bold are left out where no small change could be missing.

**2. What was to be undone is known however fail-before ends**
(`3b70dbc`, `ac95e62`). `fail-before.json` has `filesToUndo`, the files
that were to be undone and were not, and `filesNotSorted`, those the
check had not sorted when it ended. Each file of a change is now in
exactly one list of that output. The receipt names both kinds:

> Not undone, as the check ended before that: `Sources/Lib/Lib.swift`.
> Kept: the test file `Tests/LibTests/LibTests.swift`. What changed in
> them is not judged here.

And where small changes are listed and fail-before gives no answer, it
says what neither check looks at:

> Lines only removed and files that are not Swift are not judged here,
> and not counted below.

The three fields are absent where they would be empty, and no schema is
renamed. `b55d108` records the 15 expected files this changes, 8
`fail-before.json` and 7 `receipt.md`, and no other.

**An expectation that was wrong.** Addendum 6 said that Z4 holds with
these words. At first it did not: row 19 was 69 lines for 68, so b held
in 21 of 22. The rule stayed and the words gave way (Addendum 7), and
one more receipt of the set changed for it, 7 and not 6.

**What was run for it on this machine**, at `ebdd651`, the last change
to the code of the tool, with Swift 6.4.4, where the expected files were
recorded with 6.4.2:

| Command | Seen |
|---|---|
| `swift test -j 4` | 257 of 257 passed, in 25 suites; 0 failed, 0 skipped |
| `accept.py z4` | 4 of 4: the first unnoticed line is line 5 in 5 of 5; of 22 receipts 10 are shorter than they were, 12 as long and 0 longer; the other outputs are the same bytes in 22 of 22 |
| `accept.py z7`, `z8`, `z12` | 7 of 7, 6 of 6, 5 of 5 |
| `experiments/phase3-step8/check.py` | passes |
| `experiments/phase3-step9/accept.py` | 6 of 6 |
| `regression/run.py`, cases by name | 58 of 58 as expected, 0 differ, 0 unknown: 27 of 27 of `telltale mutants`, 13 of 13 receipts and 18 of 41 of fail-before, each of the 15 changed files among them |

**What was run for it on the other machine**, twice on 2026-12-24, on
macOS 26.6.2 (25G83) with Xcode 27.2 (27B52) and Swift 6.4.2, 6
processors and 10 GiB of memory. The first run is
`bc-acdb4a8d-51d0-5e4b-b604-45760d0874df`, 05:52:20 to 06:24:10 UTC, and
the second `bc-67b55b61-58e2-5e96-a583-922ad8ea95fb`, 07:56:52 to
08:34:56 UTC:

| | First run, at `a2e3f28` | Second run, at `17a1461` |
|---|---|---|
| `swift build -j 4` | passed, 251.013 s | passed, 270.272 s |
| `swift test -j 4` | 257 of 257 passed, in 25 suites; 124.274 s | 257 of 257 passed, in 25 suites, 0 failed, 0 skipped; 74.026 s |
| `regression/run.py run --tool …` | **83 of 84 as expected, 1 differs, 0 unknown**; 1,058.581 s | **83 of 84 as expected, 0 differ, 1 unknown**; 1,054.776 s |
| of these, `commands/swift-test` | **differs**, 61.1 s | as expected, 58.7 s: 257 of 257 passed |
| of these, `commands/phase3-step9-accept` | as expected, 99.0 s: 6 of 6 met, 0 of 70 steps killed | **unknown**, 81.1 s: 5 of 6 met, 1 unknown |
| `accept.py z4` | 4 of 4 | 4 of 4 |
| `accept.py z7` | 7 of 7 | 7 of 7 |
| `accept.py z8` | 6 of 6 | 6 of 6 |
| `accept.py z12` | 5 of 5 | 5 of 5 |

In both, each of the 15 expected files this branch changed was matched
byte for byte, and all 41 cases of fail-before and all 13 receipts were
as expected. After both the checkout was at the commit it was given,
with nothing changed. The archive of the second run's logs has the
SHA-256
`09d36e442340d2497c4542595f2505782290743f3af02f61299beb38a45b02a1`.

**Between the two** only `TimeLimitTests.swift` (`607db7a`, `86d1273`),
this report and the plan (`c3e5f22`, `17a1461`) changed. `Sources/`,
`action/`, `regression/` and the script of
`commands/phase3-step9-accept` are the same in both. The two runs fall
short in different cases, and each of the two cases was as expected in
the other run. That is not one run of 84 of 84, and is not counted as
one here.

**The one that differed**, at `a2e3f28`, is `commands/swift-test`, which
runs the tool's own tests. 256 of 257 passed. The one that failed is
`whatTheTestsWriteOverASourceFileIsNotTakenForTheCommits` in
`TimeLimitTests.swift`, which `ebdd651` had added, for one of its two
arguments. It gives `telltale mutants` a limit of 10 seconds that is to
come while the mutation tool runs. The limit came earlier, before the
changed files were sorted, so nothing the test asks about had happened
yet. The tests were run three times in that run, by themselves and in
two cases of the set, and this failed in one of the three.

Why it took so long that once is not known. What comes before the
mutation tool in that test took 2.6 to 3.3 seconds in 40 of 40 runs on
this machine. The log does not say which command was slow, and by it no
other test was still running, so it was not the load of the other tests.

**What was done for it** (`607db7a`, the test alone). The stand-in for
the mutation tool leaves a mark when it is run. If the limit came before
the mark, the check is run again with 30 seconds, and then with 90, and
only the run with the mark is judged. Without a mark the test fails, and
every assertion is as it was. With a step made 12 seconds slow, the old
test fails with the same four assertions as on the other machine and the
new one passes. With the fault that the test is there for put back into
the tool, the new one fails, 3 of 3 ways. `swift test -j 4` here: 257 of
257 passed.

**One more test of the same kind** (`86d1273`, that test alone).
`aLimitReachedInTheTestsLeavesWhatWasToBeUndoneKnown`, which this branch
had added too, rested on the machine's speed in the same way, with a
limit of 5 seconds. It had not failed by itself. It is put right in the
same way, with 5 seconds, then 30, then 90. With a step made 6 seconds
slow, the old test fails and the new one passes. With what it guards
taken out of the tool, that the files to undo are known at the limit,
the new one fails, 4 of 4 ways. Its assertions are as they were, but
that the limit in the reason is the one of the run that is judged.
`swift test -j 4` here: 257 of 257 passed.

At `17a1461` both passed on the other machine, in the tests by
themselves and in `commands/swift-test`: the first in 26.946 and 27.296
seconds, the second in 5.414 and 5.360. By those seconds neither needed
its longer limit there, so what was slow at `a2e3f28` did not come
again, and is still not known.

**The one that is unknown**, at `17a1461`, is
`commands/phase3-step9-accept`. Its script first tries whether
`sandbox-exec` can be used. That try ended with status -9, which is
signal 9, so the steps ran without a sandbox, and the check of K4 that
nothing is written outside the case's folder is unknown, with no count
of killed steps. The script ended with "5 of 6 expectations met here, 1
unknown; the runner's own check passes." Its K8, the tool's own tests,
passed, 257 of 257 in 57.214 seconds. Why the try ended so is not known.

**The pinned mutation tool itself** was run at `f5d6817`, and not again
after it, on a made package of two functions, both changed. With
`// muter:disable` above them it listed 0 changes, nothing was built,
and the receipt said where the comment is. Without it, it listed 6, of
which a test caught 4 and none noticed 2, and there was no such
sentence. With `muter:disable-next-line` above one of the two lines it
listed 3, with the sentence. The third form the tool reads,
`muter:disable-declaration`, was not run with the tool. The package is
not kept in the repository, and no case of the set holds the comment.

**The outside review.** It read the branch at `2ace94c`, before it was
pushed: the code, the tests, the expected files, and this report and the
plan. It made 4 findings, 1 medium and 3 low. All 4 held against the
code and are put right in `ebdd651`, by rules written first (Addendum 8,
`9518997`):

| Severity | Finding | What was done |
|---|---|---|
| medium | The text of a changed file was read after the project's tests had run beside it, so a test that writes over a source could hide a `muter:disable`, or show one that is not in the commit. A line's text was read the same way before this step | It is read once, before anything runs |
| low | A place with a long path lost its line's number in the receipt | The path alone is cut |
| low | A file whose name is only spaces was "(nothing)" in a list of files | It is "(a name that cannot be shown)" |
| low | The terminal's summary of fail-before gave counts without their whole where nothing was undone | One sentence, with the whole first |

No expected file changed for them. What was changed after that review,
`ebdd651`, `607db7a`, `86d1273` and what this report says of them, has
had no second outside review, by the owner's choice. It was read by the
session that wrote the rules, each fix has a test that fails without it,
and the two tables above are of the code with the four fixes.

**What the close-out does not do:**

- The rule is on the text, so it also finds a string or a sentence that
  only names `muter:disable`. The receipt does not say which lines were
  left out of the list, or that any was.
- If a later version of the mutation tool names the comment otherwise,
  no case would notice.
- Of lines only removed the receipt says that they are not judged, and
  not which they are.

**The caches on GitHub.** The merge changed 5 files under `Sources/`,
and a push to `main` which changes a file there is to start
`telltale caches`, the workflow that makes the caches every pull request
reads. It did not run. The message of the merged commit quotes the
marker in brackets that tells GitHub to skip the workflows of a push,
and GitHub reads the whole message. The run of `telltale caches` for the
merge of pull request 19, `51416463681`, had ended after 15 minutes
without a runner: "The job was not acquired by Runner of type hosted
even after multiple attempts". So the last run that made the caches is
`49084416048`, of 2026-12-13, and the caches hold no telltale of the
`Sources/` at `d152420`. On 2026-12-24 the workflow was started by hand
at that commit, as run `51579650262`, which had started and not ended
when this was written.

## What decides

- **The four parts** are built by the owner's decision (37) and not by a
  measurement. What each was to do is held by Z1 to Z5, Z7 to Z9 and
  Z12, with what is open in Z5 and Z8 as in the table.
- **I3 and I4:** rules 1 and 2 of part B are unknown, since no run of
  the tests ended, and Z6 lets no idea through where the model is not
  shown to hold. Neither is built.
- **Z10:** the head of pull request 19 is 84 of 84. The close-out has no
  run that is. It has two of 83 of 84, one with a case that differs,
  since put right, and one with a case that is unknown, and unknown is
  not a pass. The owner chose to open its pull request with that written
  down, and it was merged so.

## Put to the owner

`ACCEPTANCE.md` names two candidates for what comes next, the first two
here. This report recommends the second sort first: it is what the phase
asks. A test that fails by chance was seen once on a runner and in 0 of
13 second runs of the replay, so it is less likely to change a sort, but
it should be dealt with before an outside project is asked.

1. **A second sort**, of pull requests the tool was not built against.
2. **C5: a test that fails by chance is named as noticing the change.**
   It is the only open point here that can make the tool say something
   untrue, and it gets its own rules first.
3. **I3 and I4**, once there is a machine that runs macOS 27.
4. **The first pull request after the merge that runs the workflow.** It
   is to show the second half of Z8, so its last commit must not have
   `[skip ci]`.
   Z8 names the first pull request after the merge, which was pull
   request 20, and that ran nothing. A trial pull request, not to be
   merged and not opened yet, can show whether a run that succeeds keeps
   its logs, but does not meet Z8 to the letter.
5. **A case of the set that holds `muter:disable`**, with the pinned
   tool. Put off by the owner.
6. **What `ACCEPTANCE.md` left, with its reasons:** "Not run." for a
   check that was not asked for; a fork's pull request under one check;
   the caches' workflow, which makes the mutation tool's for a
   repository that never asks for it; a trial on GitHub of the form
   another repository calls; and, from step 2, the wait of 50 ms, a
   folder given for `--tool`, and the time GitHub shows on an unchanged
   comment.

## What this step does not show

- **That a reviewer acts more often.** Step 3's count was act 3, lean 3,
  nothing 16 and no receipt 2, of 24. Nothing here changes it. The first
  half of part A makes a receipt with nothing in it cheap, and the second
  makes one with something in it quicker to read. Whether that is worth
  more to a reviewer takes the second sort, which is the owner's to ask
  for.
- **Anything on GitHub.** The deadline, the upload of the logs and the
  comment with the new receipt have not run there, and no check ran on
  pull request 19 or 20.
- **84 of 84 at the close-out's head in one run.** The two runs of the
  set gave 83 each, as the section on the close-out says.
- **That the limits are the right ones.** The 4 minutes kept back for
  what comes after the checks, and the 500 files, 5 MB and 100 MB of the
  logs, are choices and follow from nothing measured.
- **That the two rows of step 3 without a receipt would have one now.**
  They were not run again.
- **The seconds the early end saves.** The 23% above is worked out from
  step 3's kept times, and is the most it can be.
- **Where the time goes on a large package.** That was part B, and it is
  as open as it was.

## Nothing private (Z11)

`ACCEPTANCE.md`, `accept.py`, `profile.py`, this report and `PLAN.md`,
and every line added since the step began (`git diff f0163f9..HEAD`,
which holds the close-out's `git diff 48aa095..HEAD`), were searched for
a path of the machine, an address of e-mail, a token and the machine's
name, and this report and what changed in `PLAN.md` were read for the
name of a person. Beside this paragraph there are four hits, and none
is private: a made-up address at `example.invalid` in `profile.py`, and
three lines of a unit test with a manifest named
`Package@swift-5.9.swift`, which only looks like an address. What the
other machine wrote was not searched, since it is not here.

## How to run it again

```sh
swift build -j 4
swift test -j 4
python3 regression/run.py run --tool <swift-mutator>
python3 experiments/phase4-step4/accept.py z1 --repos <folder>
python3 experiments/phase4-step4/accept.py z4
python3 experiments/phase4-step4/accept.py z7 --tool <swift-mutator>
python3 experiments/phase4-step4/accept.py z8 --tool <swift-mutator>
python3 experiments/phase4-step4/accept.py z9 --repos <folder>
python3 experiments/phase4-step4/accept.py z12
python3 experiments/phase4-step4/profile.py self-test
python3 experiments/phase4-step4/profile.py run --out <folder outside the checkout>
```

- **`<swift-mutator>`** is the mutation tool at the pinned commit.
  `experiments/phase1-step2/REPORT.md` says how it is built. Without it
  the cases that use it, 3 of Z7's 7 checks and Z8 are unknown.
- **The set** also needs `cmark-gfm` on PATH and macOS's `sandbox-exec`
  for one case, and no network.
- **`z1` and `z9`** need the clones of step 3's three packages, by
  default under `.work/repos/`, and build no package. `z1` needs the
  network only if a package's description does.
- **`z4`** needs this checkout's build of telltale and no clone, and
  **`z7`** and **`z8`** need that build and build small packages.
  **`z12`** needs no build, no mutation tool and no git.
- **`profile.py run`** needs macOS, git, Swift 6.4 or later, perl, ps,
  shasum, the network, 20 GB and a checkout with nothing uncommitted. It
  builds the pinned tool itself unless `--tool` names one. Its runs of
  the tests did not load on macOS 26.6.2. How long a whole run takes is
  not measured.
