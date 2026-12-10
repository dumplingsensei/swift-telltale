# Phase 3, step 3: a change with nothing for the checks to look at

Run on 2026-12-10. On this machine: Swift 6.4.2 (Xcode 27.2), macOS
27.2.1, arm64, four build jobs. On GitHub: `macos-15` runners, arm64,
with Xcode 26.3 for its SDK and the toolchain of Swift 6.4.2. What this
step had to show was fixed in `ACCEPTANCE.md` before the code was
written.

## Result

**Nine of the ten expectations pass. S6 fails.**

- **What decides.** `ACCEPTANCE.md` gives "a change with nothing to
  look at costs seconds and says so in a sentence" for all ten passing.
  Not all ten pass, so that is not the result of the step as its rule
  has it. It is what S1, S2, S4 and S8 show, each for the cases it
  tried. The rule has no word for a failed S6. Of its other two cases,
  the one for S8 did not come about, and the one for S3 and S4 did in
  part: see "The rule, as applied".
- **On GitHub, one pull request with nothing to look at.** The step
  that runs the two checks took 5 seconds. In the last run of that kind
  before this step, on another pull request, it took 67. The jobs took
  1 minute 19 seconds and 2 minutes 15.
- **S6 fails as written, and the expectation was wrong, not the step.**
  It says that on a manifest that does not compile `telltale mutants`
  ends with status 1, as before. It ends with status 2 and writes no
  output, and so does the tool before this step. What S6 is for holds:
  where the files cannot be sorted before a build, both checks go on as
  they did. `ACCEPTANCE.md` has no rule for a failed S6. Nothing was
  changed for it: see "The manifest that does not compile".
- **A review found a fault that the runner had passed.** S4 says "one
  sentence", and the code had two. The runner held the output against
  the text of the code, so it passed. It is one sentence since the
  review, before any run on GitHub.
- **The review also found two things an early end no longer sees.** They
  stay, and are written under the expectations as added after it: see
  "What an early end leaves out".

| Expectation | Result | Evidence |
|---|---|---|
| S1. A change to no Swift file | pass | `telltale mutants`: status 0, judged, 0 lines in source files, no run of the unchanged project, no attempt, 1.7 s. `telltale fail-before`: not determinable, "nothing to undo", 0 of 0 tests, 1.2 s. No build in either work folder |
| S2. A change to tests only | pass | The same, in 1.2 s and 1.1 s, and 1 of the 1 changed lines counted as a line of test files |
| S3. A change that has something to look at gives what it gave | pass | Step 9's runner, run with the tool as merged: 11 of its 12 checks pass. The one that does not is F3, on its count of tests, 0 of 0 where it expects 7 of 7, which S3 names. F3's check ends at the count: what it asks after it was looked at by hand, and holds (`by-hand/f3-rest.txt`) |
| S4. The receipt | pass | Of S1's and S2's outputs: the one sentence, no table, no "0 of 0". Of a made change with source lines, and of this repository's `fa5d2c8`: 3 files each, byte for byte what the tool at `7da0dbe` makes of the same outputs |
| S5. A source file with comments only is not such a change | pass | Built and tested: 1 line in a source file, a comment, and the output has the run of the unchanged project, with 1 test |
| S6. Where the package's description cannot be had | **fail** | `telltale mutants`: status 2 and no output, where S6 says 1. The tool before this step, at `7da0dbe`: the same. `telltale fail-before`: status 1, not determinable, the project does not build with the change, as S6 says |
| S7. The unit tests pass | pass | 140 of 140, one of them new, for the sentence |
| S8. On GitHub | pass | Run 2, on pull request 22, which changes no source file: the comment has the sentence and no table, and the step that runs the two checks took 5 seconds |
| S9. Nothing private | pass | The 11 outputs and receipts that are kept hold no path or name of this machine |
| S10. The runs on GitHub were few | pass | 2 of the 3 it allows |

`acceptance.json` is the runner's record of S1, S2, S4, S5, S6 and S9,
and `outputs/` what the checks wrote. `step9-again.json` is S3, as run
after the review.
`runs/` holds the record of the two runs on GitHub, the lines of their
logs, the comments and the annotations. `by-hand/` holds what was tried
by hand.

## What was built

- **`telltale mutants` sorts the changed lines before it builds.** It
  reads the package's description, which takes no build: on the made
  packages here the whole check then took under two seconds. If no
  changed line is in a source file, it ends there: judged, the lines
  counted by the kind of file they are in, no run of the unchanged
  project in its output, and the mutation tool not started.
- **`telltale fail-before` sorts the files of the change before it
  builds.** If nothing of the change would be undone, it ends there:
  not determinable, nothing to undo, 0 of 0 tests.
- **The two ask different things.** A change can end one early and not
  the other: a changed resource of a target that is no test target has
  no source line, and is still a file to undo. No such change was tried.
- **Where the sorting cannot be done before a build**, or a file of the
  change stands in the way of undoing it, both go on as before this
  step, and sort where they did before it: `telltale mutants` after the
  run of the unchanged project, however that ended, and
  `telltale fail-before` after the build and the tests with the change,
  if they ended well.
- **The receipt's part for the check that changes lines is one
  sentence** where no line was added or changed in a source file. The
  other check keeps its own part, and a check that judged nothing still
  says why first: "No line was
  added or changed in a source file, so there was no line to try a
  small change on, and this check, which looks at source lines only,
  says nothing of the other files of the change." The list and the two
  tables of "0 of 0" are gone for such a change.

## The two runs on GitHub

| Run | What started it | Job | Rounded up | The two checks | What it showed |
|---|---|---|---|---|---|
| 1 | pull request 21 opened: this step's code | 9 min 33 s | 10 min | 8 min 27 s | A change to source files, checked by the tool before this step |
| 2 | pull request 22 opened: this report's first commit | 1 min 19 s | 2 min | 5 s | S8 |

Both read the two caches of the default branch, and neither made
anything a cache had.

**Run 2 against the last run of its kind.** Run 4 of step 2 was of the
same kind of change, to no source file, with the same two caches, and
with the tool before this step.

| | Run 4 of step 2 | Run 2 of this step |
|---|---|---|
| The setup | 20 s | 22 s |
| telltale built from the base branch | 37 s | 42 s |
| The two checks and the receipt | 67 s | 5 s |
| The job | 2 min 15 s | 1 min 19 s |

This is one run of each, of two pull requests, on two runners. Both
are changes to text files and no Swift file, and the keys of the caches
and the toolchain are the same in both. Of run 2's 79 seconds, 64 were
the setup and the build of telltale.

**Run 1 is not a run of this step's tool.** A pull request is checked
with the tool of its base branch, and pull request 21 is the one that
brought this step's tool there. It changes 152 lines in source files,
so the tool before this step built and tested it: 66 small changes
tried, 64 of them on 36 of the 152 lines. 7 minutes 21 seconds went by
from the start of the step to the line that says `telltale mutants`
ended, and 66 seconds more to the line for the other check. The guess
before it was three to five minutes for the job, made from the runs of
step 2, which were all of changes to no source file. The job took
about twice that. What made this run long was not looked into further:
it is one run, of one change, and nothing here tells the number of
small changes from the size of the change.

That run also showed what step 2 could not: lines that no test noticed
are marked on the diff. Ten were, and a notice says that 24 more of the
34 are in `receipt.json` (`runs/run1-annotations.json`).

**What the two runs cost was not read from the account.** At GitHub's
price of $0.062 for a minute of this kind of runner, the 12 minutes are
$0.74, and run 1's 10 are $0.62 of it.

## What the receipt of this step's own pull request says

Run 1's comment is the tool's word on this step's code
(`runs/pr21-comments-after-run1.json`).

- **Without the change the tests do not build**, since the new unit
  test names what the change adds. So that check shows nothing, and says
  so.
- **No test noticed some small change on 34 of the 36 lines** that had
  any. The comment lists 20 of the 34. The whole receipt is the run's
  artifact, kept here as `runs/run1-receipt.json`. By it, for 32 of the
  34 lines no test enters the block the line is in: 22 of them in
  `FailBefore.swift`, 9 in `MutantsRun.swift` and 1 in `Report.swift`.
  On the other 2 a test ran the line and no test failed.

Of the 32: the receipt says that no test enters those blocks. It does
not say why. The test files do: none of them makes a `MutantsRun` or a
`FailBeforeRun` and runs it, and 31 of the lines are in those two
functions, which clone a project and build it. They are tried by this
step's runner and by step 9's, on made packages and on public ones, and
those are no part of `swift test`. The tool sees what `swift test` runs
and nothing else, so code tried another way looks to it like code not
tried. That was so before this step: the step moved lines of those
functions, and moved lines count as changed.

Of the other 3, which are of this step's own new lines:

- `Receipt.swift`, the line that asks whether any source line changed:
  a test ran it, and `>` to `!=` went unnoticed. A count is never below
  nought, so the two say the same.
- `Report.swift`, the line that decides whether the summary printed by
  `telltale mutants` has its sentence for such a change: tests ran it,
  and none of six small changes was noticed. The line after it, which
  adds the sentence, no test enters. No unit test asks for that sentence
  or for its absence. That is a test this step did not write.

## The manifest that does not compile

S6 was written to hold the early end to its bound: where the package's
description cannot be had, a check must not end early, and must say
what it said before. The case is a package whose manifest does not
compile, with a change to a text file.

`telltale fail-before` does that. It tries to sort the files, cannot,
goes on to build, and says that the project does not build with the
change: status 1.

`telltale mutants` goes on to build too. The build fails. Then, before
it turns that into "nothing judged", it asks for the package's
description again, to count the lines by kind, and that throws: status
2, `error: fatalError`, no output. The tool before this step does the
same on the same package (`acceptance.json`). S6 says status 1 "as
before", so it was wrong about what "before" was. It was written
without running the tool before this step on such a package.

So the step changed nothing here, and S6 fails as written. In a
workflow's run, the script that runs the checks takes status 2 as a
check that could not be run, and ends with status 1: by the script, the
run fails, with no receipt, and keeps its logs. That is no pass, and it
is no receipt either. It was read from the script and not tried on
GitHub. Whether `telltale mutants` should say "nothing judged, the
unchanged project does not build" for such a package, so that the
receipt can say it, is a question for a later step. It was not changed
in this one, which would have been a change to make a result fit.

## The rule, as applied

`ACCEPTANCE.md` decides by three cases, and none of them is the case of
this step.

**All pass.** Not so: S6 fails. The rule has no case for that. What was
done: nothing was changed for S6, the step is kept, and the manifest
that does not compile is written down as open.

**S8 fails on the time.** Not so.

**S3 or S4 shows a difference that is not named: a fault of this step,
to fix and to say.** S3's run is step 9's runner, and its outputs were
held against the ones that step kept. Five of them differ in the run
made after the review, and a sixth did in the run before it. They
differ in four ways.

- *The count of tests of a fixture changed alone*, 0 of 0 where it was
  7 of 7. Named in S3.
- *The count of tests of a change to tests only*, 0 of 0 where it was 3
  of 3. S3 does not name it, and no check of step 9's runner looks at
  it. `ACCEPTANCE.md` names it above S3: what is to be built says that
  the output of an early end counts no test, and S2 expects 0 of 0 for
  a change to tests only. So it is taken as named, and as no fault. S3
  should have named it with the other.
- *The words of one reason*, in three outputs: "in an import" is new in
  them. That is step 1 of this phase, which changed how test code is
  told, after step 9's outputs were kept. The tool before this step
  has the same words. Not of this step.
- *The list of build errors of `apple/swift-collections` pull request
  827.* In the first run it had 4 errors, of one test file, where step
  9 kept 5, of two. The result is the same: without the change the
  tests do not build. This is named nowhere. Sixteen runs were made by
  hand to see whose it is, eight of each tool
  (`by-hand/827-runs.txt`). The tool before this step gave the 5 errors
  in 7 of 8 runs and another list, of 1 error, in 1 of 8. This step's
  tool gave the 5 in 4 of 8 and the 4 in 4 of 8. So the list differs
  from run to run with either tool, which makes it no difference
  between the two that one run can show, and it was not taken as a
  fault of this step. That is a judgement, and the rule as written does
  not ask for one. Whether the step makes a shorter list come more
  often is not known: 4 of 8 against 1 of 8 does not say. The build
  those errors are of is made in a clone of its own, from nothing, where
  none of this step's code runs. Why the list differs was not looked
  into further.

S4's check showed no difference. The review showed one that S4's check
had passed: two sentences for "one sentence". That was a fault of this
step, and it was fixed, as said above.

## What an early end leaves out

`ACCEPTANCE.md` names one thing beforehand: for such a change, telltale
no longer says that the project does not build or that its tests fail.
The review found two more. Both are in `ACCEPTANCE.md` under "Added
after a review of the code", and neither was changed.

- **A run of the tests that writes over the manifest.** Before this
  step the files were sorted after the tests had run, in the same clone.
  The review made a package whose manifest leaves a source file out and
  whose test puts it back in. The tool before this step counted that
  file's lines as source lines, and undid the file. This step's sorts by
  the manifest the commit has, finds no source file changed, and ends.
  The commit's manifest is what a build of the merged change reads, so
  the early answer is the one that holds for the commit. And no check
  can know what a test will write without running it, which is what the
  early end is there to save. This was the review's case, run by the
  reviewer. It was not run again for this report.
- **A mutation tool that fails when it is started.** For a change with
  no source line the tool is not started, so that is not found out.
  Before this step it was started, and the result was "nothing judged".
  The review tried it with a program that only fails in the tool's
  place. A tool that is not there, or is no program, is still refused:
  the file is read before the sorting, for the sum of it the output
  holds.

## What the reviews found

Two reviews: one of the code, after it was committed and before it was
pushed, and one of this report. **Of the code first.** The reviewer ran the unit tests, the runner's cases but for the
mutation tool, which its checkout did not have, and cases of its own.
The review itself is not kept in the repository: what is said of it
here is its record.

Seven findings. Three were taken, three stay as they are, and one was
already in the record.

1. **An early end can skip what the full check would look at**, where
   a run of the tests changes the manifest. Stays: see above.
2. **S6 fails as written.** The record already said so.
3. **The runner would have kept any JSON file in its work folder**, and
   looked through them for this machine's paths only, not for another's
   home folder. The work folder did hold three such files, of the runs
   by hand on pull request 827, made after the runner's last run: the
   next run would have kept them. The runner now names the 11 files it
   keeps, looks through those, and looks for `/home/` too.
4. **A mutation tool that fails when started is not found out** for
   such a change. Stays: see above.
5. **S4 was recorded as passed with two sentences.** Taken: the
   sentence is one, and a unit test counts its full stops.
6. **A change that goes on to a build, and builds and passes, is
   sorted twice** by `telltale fail-before`, once before the build and
   once after. The first sorting is two more calls of `git` for every
   changed path, and more for each changed source file of a target that
   is no test target, whose two versions are read: for a change of 500
   files, a thousand calls and more. Stays. It was not timed. The second
   sorting is what the check did before this step, and it is what S3
   was run against.
7. **The note on pull request 827 said that the list of a build's
   errors differs from run to run with both tools.** The tool before
   this step had been run once. It has been run eight times since: see
   "The rule, as applied".

It found no count without its denominator and no place where a model
decides.

**Of this report**, eight findings, all taken. The first three changed
what it says most.

1. **S3 was given as passed on a run of the tool before the review**,
   and F3's check ends at the count, so three things it asks were not
   looked at. Step 9's runner was run again with the tool as merged,
   and the three were looked at by hand.
2. **The rule in `ACCEPTANCE.md` was left half applied.** The report
   gave the rule's words for "all pass" with S6 failed, and named a
   second count that changed without holding it against the rule.
   "The rule, as applied" is new. Writing it brought the list of build
   errors of pull request 827 under the rule too, and the twelve more
   runs that are in it.
3. **The receipt of pull request 21 was given as showing that the
   function that runs a whole check has no unit test.** It shows that
   no test enters those lines. The comment lists 20 of the 34 lines.
   The whole receipt is kept now, and what the test files show is said
   apart from what the receipt shows. Reading the whole of it brought
   up the sentence of the summary that no unit test asks for.
4. **The times said more than two runs show**: a rule for what makes a
   run long, from one run, and "about a second" for the sorting, which
   was not timed alone.
5. **`PLAN.md` gave the one sentence as the whole receipt.** It is the
   part of one check, and the two checks end early on different
   things.
6. **`telltale fail-before` was said to sort twice in every run that
   builds.** It does where the build and the tests end well. And the
   count of `git` calls was of part of the sorting.
7. **"A mutation tool that cannot run" was too wide.** One that is not
   there is still refused. It is one that fails when started.
8. **Two counts without their whole, and a repository named without
   its owner.**

It recomputed the times, the rounded minutes and the price, and found
them as given. It could not read the runs on GitHub, the artifact or
the first review.

## Limits

- **S3 was first run with the tool as it was before the review**, at
  `8921872`, and this report first gave that run for it. A review of
  the report said that this leaves S3 not known for the tool as merged,
  whose code differs in the receipt's sentence and in comments, 8 lines
  in and 6 out. The runner was then run again, all 34 cases, with the
  tool as merged: the same 11 of 12. The record kept is of that run.
- **Step 9's runner does not look at all that the step changed.** F3's
  check ends at the count, and the rest was looked at by hand. The count
  of the case of a change to tests only, and the list of build errors
  of pull request 827, are looked at by no check of it.
- **Whether this step makes a shorter list of build errors come more
  often is not known**: 4 of 8 runs against 1 of 8, as said above.
- **S8 is one run**, of a pull request that changes text files and no
  Swift file. A pull request that changes tests only was tried on this
  machine and not on GitHub.
- **For a change that ends early, telltale says nothing of whether the
  project builds**, of its tests, or of the mutation tool, as said above
  and in `ACCEPTANCE.md`.
- **A change whose only source lines are blank or comments is still
  built and tested**, as S5 shows.
- **Of the 79 seconds run 2 took, 42 built telltale** from the base
  branch, which every run for a pull request does. Not changed in this
  step.
- **The function that runs a whole check has no unit test**, in either
  check, by the test files. And the summary's sentence for a change with
  no source line has none, by the receipt of pull request 21.
- **GitHub warns of the version of Node.js the three actions are made
  for**, as in step 2. Not changed in this step.

## Reproducing

```sh
swift build -j 4
swift test -j 4
python3 experiments/phase3-step3/accept.py run     # 73 s here, after the build
python3 experiments/phase3-step3/accept.py old     # builds the tool at 7da0dbe in a worktree
python3 experiments/phase3-step3/accept.py check   # ends with status 1: S6
```

S3, which takes about a quarter of an hour:

```sh
python3 experiments/phase1-step9/accept.py run <the cases its docstring lists>
python3 experiments/phase1-step9/accept.py run 888 885 825 827
python3 experiments/phase1-step9/accept.py run mutants-fixture mutants-early
python3 experiments/phase1-step9/accept.py check   # ends with status 1: F3
```

Both need the mutation tool that `experiments/phase1-step2/REPORT.md`
says how to build. Step 9's runner writes over that step's own record:
that was put back after the run, with the new record kept here as
`step9-again.json`.

The record of a run on GitHub, for its number in `runs/runs.json`:

```sh
gh api repos/<owner>/<repository>/actions/runs/<run>/jobs
gh run view <run> --log
gh api repos/<owner>/<repository>/issues/<pull request>/comments
```
