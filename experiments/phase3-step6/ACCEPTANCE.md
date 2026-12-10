# Phase 3, step 6: where the time of the slow checks goes

Written on 2026-12-11, before any measurement. If an expectation below
turns out to be wrong, the report says so. It is not changed here after
the fact.

## Why

For a change with nothing to check, the two checks took 1.9 and 2.5
seconds in the one run where telltale had been built on the runner just
before, and 6.9 and 6.0, then 7.5 and 5.2, in the two runs where it came
from the cache (steps 4 and 5). Neither step looked into why.

This step finds out where the time goes. It changes neither the tool nor
the default branch's workflows. What to do about it is a later step.

## What is known before

- **Starting telltale is not the cost.** In both slow runs,
  `telltale receipt`, the third start of the same executable, ended 8 and
  9 ms after `telltale fail-before`. A cost of each start would show
  there. A cost of the first start only would leave `telltale
  fail-before`, the second, fast, and it was slow both times.
- **What each check does before it ends early**, by the code: a few git
  commands in the project, a `git clone` of it into the work folder, a
  checkout, and `swift package describe --type json` in the clone, which
  compiles the manifest. `git` and `swift` are found on PATH
  (`Shell.find`).

## What is to be built

Nothing of the tool. Under `experiments/phase3-step6/`:

- **Wrappers** for `git` and `swift`, put first on PATH, which run the
  real one and write each call's start, end, status and arguments to a
  log.
- **A sampler** of the process list, a few times a second, while the
  checks run.
- A runner that makes a commit with nothing to check and runs the two
  checks on it with the wrappers, and sums the log.

For GitHub, the workflow file of this step's own pull request only. A
pull request is run with its own workflow file and with `action/` of
its base branch, so the measuring is in the workflow file and in files
of the pull request's checkout. The pull request is not for merging; its
description says so.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed.

**M1. The wrappers see every call.** On this machine, for each of the
two checks: the log has the `git clone` and the `swift package
describe` of it, and the time between the check's start and end that no
logged call covers is under 1 second or under 20 % of the whole,
whichever is more. That time is named: telltale's own work.

**M2. The floor on this machine.** Each check run three times on the
same commit, with the wrappers. The median of each check and of each
kind of call is given.

**M3. One try at a cold start on this machine.** The same once more
with `HOME` set to a new empty folder, so that what SwiftPM keeps under
the home folder is not there. No cache of this machine is removed. If
either check then takes at least 5 seconds, the slowdown is reproduced
here, and the step goes on on this machine, with the run on GitHub
still made. If not, this machine is not used further for it.

**M4. One run on GitHub.** This step's own pull request, a change with
nothing to check, with telltale from the cache of the default branch.
Its workflow runs the two checks three times, each with new folders for
the outputs and the work:

- **A**, as the workflow runs them now, with the wrappers and the
  sampler and nothing else before them;
- **B**, the same again, right after;
- **C**, after `swift build -c release --product telltale` in the
  checkout of the base branch, as the workflow did before step 4.

The logs of the wrappers and of the sampler are kept with the run.

## What decides

**Where the time goes.** In pass A, each check's time is split by kind
of call: `git clone`, other `git`, `swift package describe`, other
`swift`, and the rest. The kind that holds at least 70 % of what pass A
takes over pass C, summed over the two checks, is where the time goes.
If no kind holds that much, the split is given and nothing is named.

**Once or every time.** Both checks of pass B at most 3.5 seconds: it is
paid once in a job. Either at least 5 seconds: it is paid every time.
Else: neither is said.

**What a build does.** Both checks of pass C at most 3.5 seconds: a
build before them takes it away. Either at least 5 seconds: it does not.
Else: neither is said.

**If pass A is not slow** (both checks at most 3.5 seconds): the
slowdown was not seen, and the step says so and names nothing.

Inside the slow call, the sampler's list of processes says what ran. A
name from it is given as seen, not as a cause.

## The runs on GitHub

One is planned. A second is allowed only if the first measures nothing,
because a wrapper or the sampler did not work; the report then says what
failed. No more than two.

## Known beforehand, and not covered

- **One run on GitHub** gives one runner. Its answer is for that runner.
- **The wrappers add time**: one shell start and two clock reads for each
  call, a few milliseconds each. M2 gives their number of calls.
- **The rest of the workflow is as it is**: the pull request posts a
  comment of pass A, as any pull request does.

## Addendum, before the run on GitHub

Written on 2026-12-11 after M1 to M3 on this machine and before the run
on GitHub. It adds to the rules above and changes none of them.

- **Pass C's rule is read only if pass B is slow** (either check at
  least 5 seconds). If B is not slow, C comes after a pass that was
  already fast, and whether it is fast says nothing of the build: the
  report then says nothing of what a build does, and the only run that
  built first is still step 4's first.
- **Pass C runs the checks with the same telltale as A and B**, the one
  from the cache, so that the build is all that differs. The workflow
  before step 4 ran the telltale it had just built. This is a choice of
  this step, and the report says so.
- **If the setup builds telltale** and does not take it from the cache,
  pass A is the case that was fast before, and the run does not measure
  the slowdown. The report then says so, and a second run is allowed,
  once the cache is there, within the limit of two runs.
- **The diff of the pull request is this step's**: 11 files, none a
  target's. Fail-before makes two calls of `git` for each file of the
  change, so it makes 31 calls of `git` other than its clone, where the commit
  of M1 to M3, with one file, made 11. Three runs of this shape on this
  machine are recorded with M1 to M3, as a reference for the run on
  GitHub. They are not M2.

## Second addendum, before the run on GitHub

Written on 2026-12-11 after a review of the branch, and still before the
run on GitHub. It narrows what the rules above can let the report say,
and changes no threshold.

- **What pass C can show** is that the checks were fast or slow after
  the build. C also comes after four checks and the time of the build,
  and a cause that ends by itself in that time would make C fast without
  the build. So where the rule says "a build before them takes it
  away", the report says the checks were fast after the build, and that
  the run cannot tell the build from the time it took.
- **Where the time goes** is named only if pass A takes longer than
  pass C, summed over the two checks. If A takes no longer, the share
  has nothing to be a share of, and nothing is named.
- **Calls that overlap** are counted once in the time the calls cover,
  and their number is given. Telltale makes its calls one after the
  other, so none should overlap.
- **The passes run whatever the one before did.** B, the build and C
  run if A fails, and do not stop the steps after them, which use pass
  A's outputs. A pass whose wrappers or sampler logged nothing says so
  in the run, as a warning; that is what a second run is allowed for.
