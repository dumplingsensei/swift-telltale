# Phase 4, step 2: fail-before by itself

Written on 2026-12-13, before the code. If an expectation below turns out
to be wrong, the report says so. It is not changed here after the fact.

## Why

Of the two checks, fail-before needs no other tool, gave an answer for
38 of 44 fixes in Phase 0, and names the tests that fail. The check that
changes each line needs the mutation tool, which a run builds for six
minutes where no cache has it, and in step 7 of Phase 3 it gave an
answer for 19 of 147 changed lines. A project may want the first
without the second. Today the workflow always runs both and always sets
the mutation tool up.

And no step has said where a job's time goes when only fail-before
runs. Step 7 of Phase 3 found that fail-before took 123 to 273 seconds
on a runner for five pull requests of `apple/swift-argument-parser`,
inside jobs that also ran the other check. How much of a job is the
setup, how much the builds and how much the tests is not known.

The owner chose this as the step after the set of checks (decision 33),
and took that set as enough to check it with (decision 34).

## What is built

**1. The configuration names the checks.** `.github/telltale.json` of
the base branch may hold `"checks"`, a list of `"mutants"` and
`"fail-before"`: both, or either one. Without the key both run, as
before. A list that is empty, that names anything else, that names one
twice, or that is no list stops the run before any check, with status 1
and a line that says which.

**2. `action/checks.sh` runs the checks named**, and makes the receipt
from the outputs there are. With `fail-before` alone it starts no
`telltale mutants`, needs no path of the mutation tool, and writes no
`mutants.json`.

**3. The setup leaves the mutation tool out when it is not asked for.**
`action/setup/action.yml` takes an input for it. With it, the setup
neither looks in the cache for the mutation tool nor builds it, and its
output of the tool's path is empty. `telltale.yml`, and
`pull-request.yml`, the form another repository calls, read the base
branch's configuration before the setup and pass that on.

**4. `telltale fail-before` can say how long its parts took.** With
`--times <file>` it writes a JSON file of its own schema: each part the
check went through, in order, with its seconds, and the whole. The
parts are at least: reading the package's description, each build, each
run of the tests, each listing of the tests, and what is left over,
named as that. `fail-before.json` is byte for byte what it is without
the option. The file holds no path of the machine. `checks.sh` asks for
it and keeps it beside the other outputs.

**5. The receipt is not changed.** `telltale receipt` already takes one
check's output without the other, and says "Not run." under the heading
of the check that is absent. Its words stay as they are in this step.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed.

**B1. Nothing else changes.** With the tool after this step,
`python3 regression/run.py run --tool <swift-mutator>` gives every case
that the set had before the step as expected, n of n, and no file under
`regression/expected/` that was there before the step is changed.

**B2. With the times or without, the same answer.** For at least five
cases of fail-before of the set, among them one of each of its four
results and one that undoes nothing, `fail-before.json` made with
`--times` is the same bytes as the one made without. n of n.

**B3. The times add up.** For each of those runs: the parts and what is
left over sum to the whole, to a hundredth of a second; the whole is
within one second of the time the command took, measured from outside;
and what is left over is under a tenth of the whole. n of n. No path of
the machine is in any of the files.

**B4. `checks.sh`, on this machine, with made packages:**

- `"checks": ["fail-before"]` and a path of the mutation tool at which
  nothing is: it ends with 0; `fail-before.json` and the receipt are
  there and `mutants.json` is not; no `telltale mutants` was started;
  `receipt.md` has "Not run." as the whole of its second section; the
  receipt is the bytes that `telltale receipt --fail-before` makes of
  that `fail-before.json`.
- `"checks": ["mutants"]`: the same the other way round.
- no `checks` key, and both named: for the same package, the same
  outputs and receipt as `checks.sh` of before this step gives, byte
  for byte but for the hash of the mutation tool's binary.
- an empty list, a name that is not a check, a check named twice, a
  value that is no list: each ends with 1 before any check is started,
  and says which.

n of n cases, each named.

**B5. A receipt of fail-before alone, in the set.** New cases of the
set: a receipt made of fail-before's output alone, for each of its four
results. In each, the second section is "Not run." and nothing else; no
count of small changes or of lines is anywhere in `receipt.md`;
`receipt.sarif` has no result; and `telltale annotations` prints
nothing for it. n of n.

**B6. The files GitHub reads are well formed.** `actionlint` has no
message for a workflow this step changes but the four known ones of
`job.workflow_repository` and `job.workflow_sha`, and `shellcheck` has
none for `action/*.sh`. Kept as a file.

**B7. Two faults.** As in step 1, each as a patch written before it is
run, in a worktree of its own: (a) `checks.sh` runs `telltale mutants`
though only `fail-before` is named; (b) `--times` changes what
`fail-before.json` holds. Each must make a case of the set, or a check
of B4, differ. n of 2.

**B8. On GitHub, fail-before alone.** Two branches of this repository
are made for the trial, both with this step's code: one whose
configuration names both checks, one that names `fail-before` alone.
The same small change to the tool, with its test, is opened as a pull
request against each. They are not for merging and are closed after.
For the pull request against the branch that names fail-before alone:

- the job's record shows the steps of the mutation tool not run;
- the run keeps `fail-before.json` and the receipt, and no
  `mutants.json`;
- there is one comment, and its receipt is byte for byte the one made
  here from the run's `fail-before.json`;
- `fail-before.json` is the same bytes as the one the other pull
  request's run kept, and as the one this machine gives for that
  commit.

**B9. Where a job's time goes.** For each of the two pull requests, two
runs of the job, the second a run of it again: four jobs. For each job,
from GitHub's record of its steps and from the times file the run
keeps: the time of the setup, split into the toolchain, the mutation
tool and telltale; of each check; within fail-before, of each part;
of the comment; and of the rest. The parts of a job sum to the job's
time to within five seconds, 4 of 4. This is a measurement and has no
bound: the report gives the four jobs side by side.

**B10. An agent and a user are told.** `AGENTS.md` and `README.md` say
how a repository asks for one check, and `PLAN.md` has the status.

**B11. Nothing private** in what the step keeps.

## What decides

B1 fails: the step changed something it was not to. That is put right
before anything else, or, if the change is meant, the report says which
cases changed and why, and the expected files are recorded again in a
commit of their own.

B8 passes: fail-before by itself is something a repository can ask for.

B9, whatever it shows, is put to the owner with what the next step
could be: if the setup is more than half of the job with fail-before
alone, the setup is where time can be had; if the builds and the tests
of the check are, there is nothing cheap to gain, and the time is the
project's own.

B8 or B9 unknown, since no run could be had: the step is done on this
machine only, and says so.

## Known beforehand, and not covered

- **A pull request from a fork.** The workflow that posts for a fork,
  and `action/fork-outputs.py`, ask for both checks' outputs. Under
  fail-before alone a fork's pull request gets no comment in this step.
  Changing that means changing the workflow whose every line step 9 of
  Phase 3 accounts for, and is a step of its own.
- **The receipt's words for a check left out.** "Not run." does not say
  that the repository asked for it so. Whether it should is the owner's
  to say; decision 11 kept the receipt's words with the owner.
- **The workflow that makes the caches** still makes the mutation
  tool's for a repository that never asks for it.
- **The form another repository calls** gets the same change, and is
  read and linted, and not run on GitHub in this step: that takes a
  change to the copy of `apple/swift-argument-parser`, which is the
  owner's to ask for.
- **One change, one package, two runs of each.** B9 is of this
  repository's own tests, which take seconds. It says where a job's
  time goes here, and not what a larger package's share would be.
- **The times of `telltale mutants`** are not split in this step.

## How B8 and B9 are run

Written on 2026-12-13, after the code and its review and before any run
of the two. Nothing above is changed.

- Three branches of this repository, all from the step's commit d6bd1b7:
  `trial-p4s2-both`, as it is; `trial-p4s2-fail-before`, with one commit
  more that names `fail-before` alone in `.github/telltale.json`; and
  `trial-p4s2-change`, with one commit more, a small change to
  `Sources/TelltaleCore/Blame.swift` with its test, which step 9 of
  Phase 3 used for its own trial and which was never merged.
- Two pull requests from the one branch `trial-p4s2-change`, one against
  each of the other two. So both are of one head commit and part from
  their base at one commit, and `fail-before.json` can be the same bytes
  in both. The second pull request's base has a commit that the head
  does not: the run finds where the two part, as it does when a base
  branch has moved on.
- Each pull request's job is run twice: the run its opening starts, and
  that run again once it has ended. No cache has a telltale of these
  sources when the first starts, so the first of each builds it and the
  second is expected to take it from the cache. Both are reported, and
  which is which.
- B8's last bullet is checked three ways: the two runs' files against
  each other, and each against the file this machine makes for that
  commit with `telltale fail-before --base` at the base branch's commit.
- B9's times are read from GitHub's record of each job's steps, to the
  second, and from the times file each run keeps.
- The pull requests are closed without merging when the runs are read,
  and the three branches are removed.
- This step's own pull request is of a workflow of after the step with
  a base branch of before it. Its run is looked at for that mix: the
  setup is given an input it does not have.

## A second trial of B8, after the tests that time commands are changed

Written on 2026-12-13, after the first trial's runs were read
(`runs/b8-trial1.json`, `runs/b9-trial1.json`) and before any run of the
second. Nothing above is changed, and the first trial's verdict stands
in the report whatever the second gives. A review from outside read this
section before any run of the second trial, and it was made more exact
after it, still before any run: how B8 is read from the record, what
makes a bullet unknown, and how this machine's file is made.

What the first trial gave: for both runs of the pull request against the
branch that names fail-before alone, B8's first three bullets are met,
and its `fail-before.json` is the same bytes as this machine's. The
last bullet is not met: the file that each run of the other pull request
kept is not those bytes, and the two differ from each other. One names a second test as failing without the change,
`TimesTests/shellHoldsTheTimeLimitTheSameWithAClock()`, a test this step
added, which expects a command to be stopped within a quarter of a
second of its limit and has nothing to do with the change. In the other
a test failed with the change, so the result is not determinable; which
test it was the run did not keep. So B8 is not met in the first trial,
and the cause, as far as it is seen, is in this step's own tests and not
in the one check being asked for by itself.

Commit 016ea1a gives those tests margins of whole seconds. The second
trial asks whether, with it, the four runs keep the same file.

- It is run as the first was: three branches, `trial2-p4s2-both`,
  `trial2-p4s2-fail-before` and `trial2-p4s2-change`, from the commit of
  this step's branch that is pushed once this section and commit e26829a
  have been reviewed, with the same two commits on top (the
  configuration that names `fail-before` alone; the change to
  `Sources/TelltaleCore/Blame.swift` with its test); two pull requests
  from the one branch; each job run twice, the second a run of it again
  once the first has ended and what it left is fetched.
- This machine's file is made for the new head commit with `--base` at
  each of the two base branches' commits, twice each, before the runs
  on GitHub are read. In the first trial it was made with `--base` at
  the commit where the head and the base part, d6bd1b7, which is the
  commit of one base branch and not of the other (9599094): not as "How
  B8 and B9 are run" has it. The tool finds where the two part by
  itself, so the same file is expected; a run with `--base` at 9599094
  is made for the first trial too and kept beside the two, if that
  commit can still be had.
- It is judged by `python3 experiments/phase4-step2/github.py check
  trial2`, as that script is at the commit the branches are made from:
  the same four bullets, each for both attempts. B8 is read from the
  record that command writes, `runs/b8-trial2.json`, and not from its
  exit status, which is 0 only if B9's sum is met as well. The second
  trial meets B8 only if each of the four bullets is `pass` for both
  attempts. A bullet is `unknown`, and so not met, if what it is read
  from is missing or does not hold together: the kept files must be of
  two runs, one for each pull request, each with its attempts 1 and 2,
  all of one head commit, each run's base and configuration its pull
  request's, and each comment on its own pull request.
- The times of its four jobs are reported beside the first trial's, as
  B9 has them. No bound.

What decides:

- The second trial meets all four bullets: fail-before by itself is
  something a repository can ask for, and the report says that it took a
  second trial and why. Four runs that agree do not show that no test of
  this package can fail by chance on a runner; the report says that too.
- The last bullet fails again: the report says so, with which test where
  a file names it. The step then does not claim B8, and what to do about
  a test that fails by chance on a runner is put to the owner.
- One of the first three bullets fails, or a bullet is unknown: the
  report says which and why, and the step does not claim B8.
- No run can be had: unknown, and the first trial's verdict is all the
  step has.

Also looked at, with no verdict: pushing this step's branch starts a run
on its own pull request, still with the tool of the default branch. In
the first such run the mutation tool's own first run of the tests failed
and nothing was judged. Whether it passes with the changed tests is
reported as seen.
