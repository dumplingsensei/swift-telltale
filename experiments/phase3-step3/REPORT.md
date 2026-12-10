# Phase 3, step 3: a change with nothing for the checks to look at

Run on 2026-12-10. On this machine: Swift 6.4.2 (Xcode 27.2), macOS
27.2.1, arm64, four build jobs. On GitHub: `macos-15` runners, arm64,
with Xcode 26.3 for its SDK and the toolchain of Swift 6.4.2. What this
step had to show was fixed in `ACCEPTANCE.md` before the code was
written.

## Result

**Nine of the ten expectations pass. S6 fails.**

- **A change with nothing to look at costs seconds now, and says so in
  a sentence.** On GitHub, the step that runs the two checks took 5
  seconds for such a pull request, where it took 67 before this step,
  and the job took 1 minute 19 seconds, where it took 2 minutes 15.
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
| S2. A change to tests only | pass | The same, in 1.2 s and 1.1 s, and 1 line counted as a line of test files |
| S3. A change that has something to look at gives what it gave | pass | Step 9's runner: 11 of its 12 checks pass. The one that does not is F3's count of tests, 0 of 0 where it expects 7 of 7, which S3 names. Run with the tool as it was before the review: see "Limits" |
| S4. The receipt | pass | Of S1's and S2's outputs: the one sentence, no table, no "0 of 0". Of a made change with source lines, and of this repository's `fa5d2c8`: 3 files each, byte for byte what the tool at `7da0dbe` makes of the same outputs |
| S5. A source file with comments only is not such a change | pass | Built and tested: 1 line in a source file, a comment, and the output has the run of the unchanged project, with 1 test |
| S6. Where the package's description cannot be had | **fail** | `telltale mutants`: status 2 and no output, where S6 says 1. The tool before this step, at `7da0dbe`: the same. `telltale fail-before`: status 1, not determinable, the project does not build with the change, as S6 says |
| S7. The unit tests pass | pass | 140, one of them new, for the sentence |
| S8. On GitHub | pass | Run 2, on pull request 22, which changes no source file: the comment has the sentence and no table, and the step that runs the two checks took 5 seconds |
| S9. Nothing private | pass | The 11 outputs and receipts that are kept hold no path or name of this machine |
| S10. The runs on GitHub were few | pass | 2 of the 3 it allows |

`acceptance.json` is the runner's record of S1, S2, S4, S5, S6 and S9,
and `outputs/` what the checks wrote. `step9-again.json` is S3.
`runs/` holds the record of the two runs on GitHub, the lines of their
logs, the comments and the annotations. `by-hand/` holds what was tried
by hand.

## What was built

- **`telltale mutants` sorts the changed lines before it builds.** It
  reads the package's description, which takes about a second and no
  build. If no changed line is in a source file, it ends there: judged,
  the lines counted by the kind of file they are in, no run of the
  unchanged project in its output, and the mutation tool not started.
- **`telltale fail-before` sorts the files of the change before it
  builds.** If nothing of the change would be undone, it ends there:
  not determinable, nothing to undo, 0 of 0 tests.
- **Where the sorting cannot be done before a build**, or a file of the
  change stands in the way of undoing it, both go on as before this
  step, and sort again after the build, as they did.
- **The receipt has one sentence** for the check that changes lines
  where no line was added or changed in a source file: "No line was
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

This is one run of each. Of the 79 seconds that are left, 64 are the
setup and the build of telltale.

**Run 1 is not a run of this step's tool.** A pull request is checked
with the tool of its base branch, and pull request 21 is the one that
brought this step's tool there. It changes 152 lines in source files,
so the tool before this step built and tested it: 66 small changes
tried, 64 of them on 36 of the 152 lines, in 7 minutes 21 seconds, and
the other check in 66 seconds. The guess before it was three to five
minutes for the job, made from the runs of step 2, which were all of
changes to no source file. What a run takes
goes with the small changes that are tried, and not with how many files
a pull request has.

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
  any. For nearly all of them the reason given is that no test enters
  the block the line is in.

The second is so. What ends a check early is in the function that runs
the whole check, which clones a project and builds it, and no unit test
calls it. It is tried by this step's runner and by step 9's, on made
packages and on public ones, and those are no part of `swift test`. The
tool sees what `swift test` runs and nothing else, so code tried another
way looks to it like code not tried. That was so before this step for
the same function: the lines show now because the step moved them.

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
- **A mutation tool that cannot run.** For a change with no source line
  the tool is not started, so a tool that fails is not found out. Before
  this step it was started, and the result was "nothing judged". The
  review tried it with a program that only fails in the tool's place.

## What the review found

One review of the code, after it was committed and before it was
pushed. The reviewer ran the unit tests, the runner's cases but for the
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
4. **A mutation tool that fails is not found out** for such a change.
   Stays: see above.
5. **S4 was recorded as passed with two sentences.** Taken: the
   sentence is one, and a unit test counts its full stops.
6. **A change that goes on to a build is sorted twice** by
   `telltale fail-before`, once before the build and once after: for a
   change of 500 files, about a thousand more calls of `git`. Stays. It
   was not timed. The second sorting is what the check did before this
   step, and it is what S3 was run against.
7. **The note on pull request 827 said that the list of a build's
   errors differs from run to run with both tools.** The tool before
   this step was run once. The note now says what four runs show.

It found no count without its denominator and no place where a model
decides.

## Limits

- **S3 was run with the tool as it was before the review.** Step 9's
  runner was run at `8921872`. The review's changes to the tool, at
  `def1763`, are the receipt's sentence and comments in the code: 8
  lines in, 6 out. The runner was not run again after them. This step's
  own five cases were, and the unit tests.
- **One of step 9's four pull requests gave a different list of build
  errors.** For swift-collections pull request 827 the result is the
  same, the tests do not build without the change, but the errors
  listed were of one test file in two runs of this step's tool and of
  two in a third. The tool before this step, run once, gave two
  (`by-hand/827-four-runs.txt`). Why was not looked into, and whether
  that tool's list differs from run to run was not tried. Step 9's
  check of it passes, since it looks at the result.
- **A second case of step 9 counts no test now**, and no check of its
  runner looks at that count: the change to tests only, 0 of 0 like
  F3's. S3 names F3 alone.
- **S8 is one run**, of a pull request that changes text files and no
  Swift file. A pull request that changes tests only was tried on this
  machine and not on GitHub.
- **For a change that ends early, telltale says nothing of whether the
  project builds**, of its tests, or of the mutation tool, as said above
  and in `ACCEPTANCE.md`.
- **A change whose only source lines are blank or comments is still
  built and tested**, as S5 shows.
- **Of the 79 seconds such a run still takes, 42 build telltale** from
  the base branch, in every run. Not changed in this step.
- **The function that runs a whole check has no unit test**, in either
  check, as the receipt of pull request 21 shows.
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

It needs the mutation tool that `experiments/phase1-step2/REPORT.md`
says how to build. S3 is `experiments/phase1-step9/accept.py`, run as
its docstring says: it writes over that step's record, which was put
back after it, with the new record kept here as `step9-again.json`.

The record of a run on GitHub, for its number in `runs/runs.json`:

```sh
gh api repos/<owner>/<repository>/actions/runs/<run>/jobs
gh run view <run> --log
gh api repos/<owner>/<repository>/issues/<pull request>/comments
```
