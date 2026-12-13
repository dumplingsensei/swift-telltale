# Phase 4, step 2: fail-before as a check by itself

Done on 2026-12-13. What was to be built and what would decide was
written in `ACCEPTANCE.md` before the code, and each trial on GitHub was
written there before its runs. The records this report rests on are in
`runs/`, the two faults of B7 in `faults/`, and what the runs on GitHub
left in `github/`. Two reviews from outside read the branch: one after
the code, one after the first trial on GitHub. What they found is below,
and the numbers here are of the runs made after each was put right.

## Result

**A repository can ask for fail-before alone, and gets it.**
`.github/telltale.json` may name the checks to run under `"checks"`.
With `fail-before` alone the setup leaves the mutation tool out, only
that check runs, the receipt says "Not run." for the other, and the
comment is posted as before. On this machine every expectation passes,
and the set of checks is at 61 of 61 with no file of what it expected
before changed.

**On GitHub it took two trials, and the first did not meet B8.** In the
first, the pull request that names fail-before alone did what was asked
in both runs and kept the same `fail-before.json` as this machine. The
two runs of the other pull request, with both checks, kept other files:
one named a test of this step as failing without the change, though it
has nothing to do with the change, and in the other a test failed with
the change, so nothing could be told. The cause, as far as it is seen,
was this step's own new tests: they timed commands with margins of
tenths of a second. Those tests were changed, a second trial was written
down, and in it all four runs kept the same file as this machine, byte
for byte. The first trial's verdict stands beside the second's.

**What this showed that was not asked.** Fail-before named a test that
failed by chance as one that notices the change, and its receipt said
so with no doubt. That is the open point "flaky tests are not handled",
seen on a runner for the first time. And the step's own pull request,
whose second run was stopped at the job's limit of 45 minutes inside
`telltale mutants`, kept nothing at all: no output, no receipt, no
comment, no log. Both are put to the owner below.

| | Expectation | Verdict | What was seen |
|---|---|---|---|
| B1 | Nothing else changes | pass | 61 of 61 cases as expected, 26 files added under `regression/expected/` since b584f07, 0 changed, 0 removed; 763.4 s at the last change to the code (`runs/b1.txt`) and 772.2 s after the tests were changed (`runs/b1-after-the-tests.txt`) |
| B2 | With the times or without, the same answer | pass | 5 of 5 cases, with 4 of the 4 results among them and one that undoes nothing (`runs/b2-b3.json`) |
| B3 | The times add up | pass | 5 of 5 runs (`runs/b2-b3.json`) |
| B4 | `checks.sh` with made packages | pass | 9 of 9 cases of the list, and 1 of 1 beyond it (`runs/b4.json`) |
| B5 | A receipt of fail-before alone, in the set | pass | 4 of 4 receipts (`runs/b5.json`) |
| B6 | The files GitHub reads are well formed | pass | `actionlint`: only the four known messages; `shellcheck`: none (`runs/b6-lint.txt`) |
| B7 | Two faults | pass | 2 of 2 caught, each by its own rule (`runs/b7.json`) |
| B8 | On GitHub, fail-before alone | **first trial: fail. Second trial: pass** | First: bullets a, b and c pass and d fails, in both attempts (`runs/b8-trial1.json`). Second: a, b, c and d pass in both attempts (`runs/b8-trial2.json`) |
| B9 | Where a job's time goes | measured | The parts sum to the job's time within five seconds, 4 of 4 in each trial (`runs/b9-trial1.json`, `runs/b9-trial2.json`) |
| B10 | An agent and a user are told | pass | `AGENTS.md` and `README.md` say how a repository asks for one check; `PLAN.md` has the status |
| B11 | Nothing private | pass | The scan below found nothing of this machine in what the step keeps |

## What was built

- **The configuration.** `"checks"` in `.github/telltale.json`:
  `mutants`, `fail-before` or both, and both without the key. An empty
  list, a name that is no check, a check named twice or a value that is
  no list stops `action/checks.sh` with 1 before any check starts, and
  it says which.
- **The setup** (`action/setup/action.yml`) takes an input,
  `mutation-tool`, and looks for or builds the mutation tool only when
  it is `'true'`. The two workflows read the base branch's
  configuration before the setup and pass `'false'` only for a list
  that is valid and does not name `mutants`.
- **The times.** `telltale fail-before --times <file>` writes how long
  each of its parts took (`git`, `clone`, `describe`, `build`, `tests`,
  `list`, what is left over, and the whole) and changes nothing of its
  result. A run of `swift test` is split where it prints "Build
  complete!". The workflow keeps the file as an artifact of its own,
  `telltale-times`.
- **The set of checks** has five more cases and an `annotations` output
  for every receipt case: 61 cases.
- **`check.py`** runs B2 to B5 and B7 on this machine. **`github.py`**
  fetches what a run on GitHub left, keeps it trimmed, and judges B8
  and measures B9 from the kept files alone; its `self-test` holds 32
  cases of evidence that is wrong or missing.

## On this machine (B1 to B7)

`swift test -j 4`: 168 tests in 18 suites pass. The set: 61 of 61 as
expected. `check.py`: B2 5 of 5, B3 5 of 5, B4 9 of 9 and one more, B5
4 of 4, B7 2 of 2 (`runs/check.txt`).

## On GitHub (B8)

Each trial is three branches of this repository: one as the step's
commit, one with a commit more that names `fail-before` alone, and one
with a small change to `Sources/TelltaleCore/Blame.swift` and its test.
Two pull requests are opened from the one branch with the change, one
against each of the other two, so both are of one head commit. Each job
is run twice, the second a run of it again. This machine's file is made
with the same tool for the same commits. All four pull requests are
closed without merging and the branches are removed.

| | First trial | Second trial |
|---|---|---|
| Step's commit the branches are from | d6bd1b7 | dab0428 |
| Pull request with fail-before alone / with both | 14 / 15 | 16 / 17 |
| a. The mutation tool's steps not run | pass, pass | pass, pass |
| b. `fail-before.json` and the receipt kept, no `mutants.json` | pass, pass | pass, pass |
| c. One comment, its receipt the bytes made here | pass, pass | pass, pass |
| d. `fail-before.json` the same bytes everywhere | **fail, fail** | pass, pass |
| Files that are this machine's bytes | 2 of 4 runs | 4 of 4 runs |
| This machine's runs, all the same bytes | 3 of 3 | 4 of 4 |

Bullet a is read from the job's log and not from GitHub's list of the
job's steps: that list does not hold the steps inside the setup. The
log has both steps of the mutation tool as skipped, and the setup's
line "The mutation tool was not asked for, and is not set up."

**What differed in the first trial.** The file of pull request 15's
first run has one name more under `failWithoutIt`:
`TelltaleCoreTests.TimesTests/shellHoldsTheTimeLimitTheSameWithAClock()`.
That test stopped a command at a limit of 0.3 s and expected the whole
to take under 0.55 s. The file of its second run says `notDeterminable`:
with the change, 168 of 169 tests passed. Which test failed is not
kept: a job that succeeds keeps no log of the checks.

**What was changed between the trials** (commits 016ea1a and a788079,
only under `Tests/`): every expectation about time in the tests is now
either a lower bound that follows from a sleep the command itself does,
or has a margin of whole seconds, and a test that starts a process ends
it on every path. Under a load that made the old tests fail 20 of 20
times here, the new ones passed 20 of 20, and each fault the tests were
written against still makes them fail. The cost: a run of this
package's tests is about ten seconds longer (fail-before's `tests`
part, two runs of them, went from 26 s to 47 s on the runner).

**What the second trial does and does not show.** Its four runs agree,
and with them B8 is met. Four runs do not show that no test of this
package can fail by chance on a runner, and nothing was changed in how
fail-before treats a test that does.

**The first trial's local runs** were made with `--base` at the commit
where the head and the base part, and not at each base branch's commit
as the plan for the trial had it. A third run with `--base` at the
other base branch's commit gave the same bytes, and the second trial's
four local runs were made against each base branch's commit, two each.

## Where a job's time goes (B9)

Seconds. The job, the setup, the checks step, the comment and the rest
are from GitHub's record of the steps; the parts inside them from the
log's timestamps and the times file. `a1` is the run a pull request's
opening started and `a2` the run of it again.

| | Trial 1: alone a1 | alone a2 | both a1 | both a2 | Trial 2: alone a1 | alone a2 | both a1 | both a2 |
|---|---|---|---|---|---|---|---|---|
| Job | 247 | 228 | 323 | 552 | 355 | 288 | 507 | 363 |
| Setup | 98 | 46 | 78 | 65 | 162 | 51 | 134 | 36 |
| – toolchain | 29.1 | 44.4 | 20.3 | 60.3 | 52.8 | 48.6 | 34.2 | 33.6 |
| – mutation tool | 0.0 | 0.0 | 0.5 | 2.5 | 0.0 | 0.0 | 0.7 | 1.3 |
| – telltale | 68.2 | 1.0 | 57.1 | 1.7 | 108.7 | 1.6 | 98.6 | 0.8 |
| Checks step | 133 | 166 | 231 | 462 | 174 | 219 | 352 | 313 |
| – mutants | not run | not run | 132.5 | 356.8 | not run | not run | 206.9 | 180.8 |
| – fail-before | 133.0 | 165.7 | 98.4 | 105.0 | 173.0 | 219.4 | 145.0 | 131.5 |
| – – build | 98.9 | 122.2 | 64.3 | 81.2 | 114.8 | 153.8 | 88.3 | 76.9 |
| – – tests | 26.2 | 25.7 | 26.8 | 18.7 | 48.2 | 46.7 | 47.2 | 47.8 |
| – – git, clone, describe, list, left over | 7.8 | 17.9 | 7.2 | 4.9 | 10.0 | 18.9 | 9.4 | 6.7 |
| Comment | 2 | 1 | 2 | 2 | 1 | 1 | 1 | 1 |
| Rest | 12 | 11 | 10 | 19 | 13 | 13 | 16 | 9 |
| Job less the sum of its parts | 2 | 4 | 2 | 4 | 5 | 4 | 4 | 4 |

- **The setup is under half of the job with fail-before alone, 4 of 4:**
  40% and 20% in the first trial, 46% and 18% in the second. The first
  run of each pull request built telltale, 57 to 109 s, since a cache
  made in one pull request's run is not given to another's; the run of
  it again took it from the cache in a second or two. In a repository
  whose default branch makes the caches, a pull request's first run is
  like the second here. What is left of the setup is the toolchain, 20
  to 60 s, nearly all of it taking it out of the cache.
- **The builds and the tests of the check are over half of the job in 3
  of those 4 jobs** (51%, 65% and 70%), and 46% in the fourth, the one
  whose setup built telltale in 109 s. In these four jobs the builds
  alone are 66 to 74% of fail-before.
- **Leaving the mutation tool out saved less than the mutants check
  took.** In 4 of 4 pairs fail-before took longer when it ran alone,
  133 to 219 s against 98 to 145 s, and the difference is in its
  builds. With both checks the mutants check builds the package first.
  Why that makes the later builds shorter was not looked into.
- **One part stood out twice:** `swift package describe` took 11.7 s
  and 12.2 s in the run again of the pull request with fail-before
  alone, and 1 to 2 s everywhere else. Not looked into.
- In the second run of pull request 15 the runner was slow as a whole:
  the mutants check took 357 s where the first run took 133 s.

By the rule written beforehand: the setup is not where time can be had.
The time of fail-before by itself is the project's own two builds and
two runs of its tests.

## The step's own pull request

It is of a workflow of after the step with a base branch of before it,
so its runs use the tool and the setup of the default branch.

- **The mix does no harm.** The setup was given an input it does not
  have. GitHub warned, `Unexpected input(s) 'mutation-tool'`, and the
  setup went on and set up all three as before. No times artifact: the
  older `checks.sh` writes no times.
- **First run** (head d6bd1b7, `github/trial1/pr13/`): 459 s. Fail-before:
  the tests do not build without the change. The mutants check: nothing
  was judged, since the mutation tool's own first run of the tests
  failed; 163 of 163 changes on 80 of 80 lines not determinable. The
  receipt points to the tool's log in the work folder, which the run did
  not keep.
- **Second run** (head dab0428, `github/own-second-run/`): stopped by
  GitHub at the job's limit of 45 minutes, 44 minutes into the checks
  step, with `telltale mutants` not ended. It kept no artifact and
  posted no comment, and the step that keeps the logs is for a job that
  failed, not one that was stopped. Whether the mutation tool's first
  run of the tests passed this time is therefore not shown. That it got
  far past the 269 s the first run's mutants check took is all that is
  seen. The change of this pull request is to the code that starts and
  stops commands, with 163 small changes listed for it; that these take
  long to try, some of them until a time limit, is likely and not shown.

## The two reviews from outside

**After the code** (eight findings, all put right; `runs/review.txt`
has each probe before and after):

1. With the clock on, the watching of a command's output ran in the
   loop that holds its time limit, so a command that wrote much could
   run past its limit. The watching is now on a thread of its own.
2. The configuration was validated with `assert`, which an environment
   variable turns off. Now plain tests, under `python3 -I`.
3. B2's check did not compare the results it said it compared.
4. The checks of the times did not notice a missing part.
5. `check.py` took the older script from the default branch as it
   happened to be; it is pinned to a commit now, and B7 counts only the
   fault's own effect.
6. A line too long for the reader made a false start of a line.
7. A missing times file passed in silence. `checks.sh` now says so, and
   B4 asks for the file.
8. The plan's status was behind, and the README did not say that a
   fork's pull request gets no comment under one check.

**After the first trial** (eight findings, all put right; the second
part of `runs/review.txt`):

1. `github.py check` could pass with one pull request's runs counted
   twice. It now holds the evidence together first: two runs, one for
   each pull request, each with its two attempts, one head commit, each
   base its pull request's, each comment on its own pull request.
2. B9 took missing or impossible measurements. Each job's inner times
   are now checked for completeness, order and agreement before its sum
   is judged.
3. `keep`'s scan for private text missed an address with capitals and a
   path written with JSON's escapes.
4. `fetch` could keep another attempt's artifacts. It now matches the
   ids the job's own log names.
5. A missing attempt ended `check` in an error and left older records.
6. The second trial's rule did not say whether B8 is read from the four
   bullets or from the command's exit status. Made exact before any run.
7. One test of a stopped command still gave its child only tenths of a
   second to start, and left a process behind when it failed.
8. The first trial's local runs were not made as planned (above).

The reviewer's own recomputation of the first trial agreed with the
records: 15 of 15 comparisons of files, 5 of 5 comments, and one job's
column of B9.

## What decides

- **B1 passes:** the step changed nothing it was not to.
- **B8:** not met in the first trial, met in the second. By the rule
  written before the second: fail-before by itself is something a
  repository can ask for, and it took a second trial because this
  step's own tests failed by chance on a runner.
- **B9:** with fail-before alone the setup is under half of the job, 4
  of 4, so the setup is not where time can be had. The builds and tests
  of the check are over half in 3 of 4; in the fourth neither rule's
  half is reached.

## Put to the owner

1. **A test that fails by chance is named as noticing the change.** Seen
   on a runner in the first trial. Fail-before runs the tests once each
   way and believes them. What it should do, such as running a test
   again before naming it, is a step of its own.
2. **A job that runs out of time keeps nothing.** The second run of the
   step's own pull request says nothing to its reader. The tool's own
   limits (an hour for the first run of the tests, six for the mutation
   tool) are longer than the job's 45 minutes. A limit inside the job's,
   with what was found so far kept, would be a step of its own.
3. **A job that succeeds keeps no log of the checks**, so a receipt that
   says "nothing was judged, see the log" points at nothing, and which
   test failed in the first trial cannot be read.
4. From `ACCEPTANCE.md`, unchanged: whether "Not run." should say that
   the repository asked for it so; a fork's pull request under one
   check; the workflow that makes the caches, which still makes the
   mutation tool's; and the form another repository calls, which is
   read and linted and not run on GitHub.

## Seen and left

- `Shell.run` waits 50 ms in its loop for each command it starts, and
  passes on the signal mask of the thread that calls it, so a command
  started from a thread that holds SIGTERM back is only ended after the
  grace period. Both are older than this step.
- `telltale mutants` may take a folder for `--tool`. Older than this
  step, not looked into.
- GitHub did not move a comment's time of last change when the run of
  it again sent the same bytes (pull request 14), though the log says
  the comment was changed. Read from the kept files; not looked into.

## Nothing private (B11)

Every file this step keeps under `experiments/phase4-step2/` was read
for a path of the machine it was made on, a host name, an address of
e-mail and a token, and `github.py keep` refuses to write a kept file
that holds one. The hits are the patterns of the two scripts
themselves, made-up values of the self-test, and paths of GitHub's own
runner in the kept lines of the logs.

## How to run it again

```sh
swift build -j 4
python3 regression/run.py run --tool <swift-mutator>
python3 experiments/phase4-step2/check.py --tool <swift-mutator>
python3 experiments/phase4-step2/github.py self-test
python3 experiments/phase4-step2/github.py check trial1   # ends with 1: B8's last bullet
python3 experiments/phase4-step2/github.py check trial2   # ends with 1: see below
```

`check trial2` gives B8 pass and B9 4 of 4 and still ends with 1: it
asks for the step's own pull request among the trial's files, and the
run of that pull request in the second trial kept nothing to fetch. It
is kept by hand in `github/own-second-run/`, and the record lists it as
the one thing unknown. B8 is read from the record, as `ACCEPTANCE.md`
says, and not from the exit status. The runs on GitHub cannot be had
again: the pull requests are closed and the branches removed.
