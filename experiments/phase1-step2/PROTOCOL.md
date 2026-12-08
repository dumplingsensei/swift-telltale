# Phase 1, step 2: protocol for the SwiftMutator trial

Written on 2026-12-09, before the tool was run on anything. The tool had been
cloned and its README read; nothing else. If a rule below turns out to be
wrong, the report says so. It is not changed here after the fact.

## Question

`PLAN.md` says: if SwiftMutator passes a hands-on trial, wrap it; if not,
write a small mutator. This file fixes what "passes" means.

## Setup

- Tool: `Joseph-Cursio/SwiftMutator` at `29ed9407`, built in release mode.
- Subject: `apple/swift-collections`, in a clone of its own under
  `.work/trial/`, so the Phase 1 harness's checkout is not disturbed.
- Every build and test gets the three package traits the Phase 0 and Phase 1
  runs used. Builds use four jobs. One build at a time.
- Tests are limited with `--filter` to the test targets that the change's
  test files belong to, as in Phase 0. The filter in use is recorded.
- A "hand check" of a mutant: apply the same change to the source by hand,
  delete the build folder, build, run the same tests, and read the result
  with the completeness rule of step 1 (declared counts, the roster of an
  unmutated run, exit status).

## Checks that decide

Each is pass, fail or unknown. Unknown counts as not passed.

- **M1. The known stale case.** Take the change of swift-collections #888
  (`--since` its base, at its merge commit). Among the mutants the tool makes
  on the changed lines of `_spanwiseZip`, pick the first, in file order,
  that a hand check shows is caught. The tool has to report that mutant as
  killed with `activated: true`, in two runs: one where the project has no
  build folder and one where it has a build folder built from the unmutated
  source. If no mutant on those lines is caught by hand, M1 is unknown.
- **M2. Nothing is lost.** With `--skip-coverage`, every mutant the tool
  lists for the changed lines (from `mutate-without-running` or its verbose
  output) has a line in the results file with an outcome. With coverage on,
  record which of them are missing. M2 passes if the `--skip-coverage` run
  loses none. Mutants missing with coverage on are reported, and tell the
  wrapper which mode to use; they do not fail M2 by themselves.
- **M3. Traits reach every invocation.** The number of tests in the tool's
  baseline run and in a mutant's run equals the number in an unmutated run
  made by hand with the same traits and filter, and is larger than the number
  without traits where the filter covers trait-gated tests. Read from the
  tool's logs.
- **M4. Outcomes are told apart in the results file.** From the file alone,
  without reading logs, each mutant can be put in exactly one of: killed by a
  failed test, killed by a crash, survived with its code run, code not run,
  timed out, did not compile. Checked against the records the runs produce;
  a class that no run produces is reported as "not observed", from the
  documentation only.
- **M5. Verdicts hold up by hand.** On the timing run below, hand-check five
  mutants: the first two reported killed and the first two reported survived
  with `activated: true`, in results-file order after sorting by path, line,
  column and operator, plus the M1 mutant. If a class has fewer than two,
  take what there is. All hand checks have to agree with the tool. A hand
  check that is itself incomplete is unknown.

**Decision rule.**

- All of M1 to M5 pass: wrap SwiftMutator.
- M1 or M5 fails: do not wrap it. A wrong verdict on the case this project
  exists for is not something a wrapper can repair.
- M2, M3 or M4 fails or is unknown, and M1 and M5 pass: wrap only if a flag
  or configuration that was tried here removes the failure. Otherwise do not
  wrap.
- M1 or M5 unknown: not decided. Say what would decide it.

## Measurements that inform but do not decide

- **Time.** One run with `--since --changed-lines` on a merged
  swift-collections PR whose changed lines give between 20 and 40 mutants
  with `--skip-coverage`. Candidates are the Phase 0 PRs in the order of
  `experiments/phase0/sample.json`; the first in range is used. Report wall
  time, the tool's own build and baseline time, and time per mutant, next to
  step 1's arithmetic for a clean rebuild per mutant (30 × 23.0 s of build).
- **A shared build that fails.** Not provoked on purpose. If a run meets
  mutants that do not compile, report what the tool did. Otherwise this
  stays "from the documentation".
- **Activation.** How many mutants come back `passed` with
  `activated: false`, with and without coverage.
- **What it leaves behind.** Folders and files the tool creates beside the
  project, and their size.

## Not covered by this trial

Xcode projects, Linux, release-mode test builds, more than one worker,
resuming and reusing runs, and every report format other than the results
file.
