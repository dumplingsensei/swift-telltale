# Phase 1, step 1: which rebuild can the engine trust?

Run on 2026-12-08. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64. Builds used
four jobs. The exact configuration is in `run-manifest.json`.

## Result

**A plain incremental `swift build` after a source edit cannot be trusted.**
On 16 real edits to swift-collections it gave test results different from a
clean build for 2. Both times a test passed that should have failed. A
two-target package reproduces it.

Every other rebuild that was tried agreed with a clean build on all 16 edits.
They are not equally safe, and the recommendation rests on more than that
count:

1. **Mutants go behind a runtime switch**, compiled once from an empty build
   folder. A hand-written switch worked on the function that went stale. The
   switch has to be visible to inlinable code: `public` or
   `@usableFromInline`.
2. **Any step that edits source and rebuilds deletes the build folder
   first.** That covers the fail-before revert and any mutant that cannot be
   put behind a switch. It is correct by construction and costs 23 seconds on
   swift-collections.
3. **An instrumented build is never rebuilt on top of.** With the default
   build system, renumbering a switch in an already instrumented build and
   rebuilding left the tests answering to the old number.
4. **The older build system is not a way out.** `--build-system native`
   agreed on all 16 edits and was faster, but it is deprecated, and in the
   two-target package it goes stale on a `@_transparent` function.

Touching every file of the targets that depend on the edited one also agreed
16 of 16 times and is usually cheaper than a clean build. It is left as a
later optimisation, because the argument that it is always enough was not
tested here (see "Limits").

## What was measured

Three experiments, each with its own script in this folder.

| Script | Question | Size |
|---|---|---|
| `rebuild.py` | After an edit, which rebuild gives the test results of a clean build, and how long does each take? | 16 edits, 8 strategies, 128 trials, plus 2 supplementary trials and a control |
| `switch_probe.py` | Does a hand-written runtime switch work on a function whose edit went stale? | 7 cases |
| `minimal_repro.py` | Does the problem show in a two-target package, and for which kinds of declaration? | 5 kinds, 2 build systems |

## Experiment 1: rebuild strategies

**Edits.** Each edit puts back a bug that a merged swift-collections PR
fixed, by applying the PR's source change in reverse on one fixed commit
(`1fafba0208`). Phase 0 had 17 such PRs whose tests caught the reverted fix;
16 apply in reverse on that commit. They are real bugs with known tests that
catch them.

| The edit touches a declaration marked | Edits |
|---|---|
| `@_alwaysEmitIntoClient` | 5 (#888, #885, #869, #845, #817) |
| `@inlinable` and nothing stronger | 7 (#884, #880, #879, #878, #873, #858, #846) |
| neither | 4 (#887, #886, #870, #847) |

These labels come from a line scan that takes the nearest declaration above
each changed line (`edits.json`). The scan does not check where a declaration
ends, and the declarations are not all functions: the marked one in #885 is a
computed property. No result depends on the labels.

**Trial.** Restore the sources and their modification times, restore a
snapshot of a build folder built from the unedited commit, apply the edit,
run the strategy, build, run the tests of the test targets that hold the
Phase 0 witnesses, and record every test's outcome. The snapshot is an APFS
clone, so every trial starts from the same state.

**Judgement.** A strategy agrees with a clean build for an edit when the same
tests ran and each one passed, failed or was skipped exactly as after a clean
build of the same edited source. A trial or reference that did not build, timed
out or left no parsed results is "unknown". None of the 130 trials is unknown.

**Control.** On the unedited commit, the 919 tests of the seven test targets
used here all pass, under both build systems (`control.json`).

### Agreement and cost

Default build system (Swift Build), 16 edits each:

| Strategy | What it does before `swift build` | Agrees with clean | Median build | Longest build |
|---|---|---|---|---|
| incremental | nothing | **14 of 16** | 6.7 s | 26.1 s |
| no-incremental-imports | nothing; all builds pass `-Xswiftc -disable-incremental-imports` | **14 of 16** | 6.6 s | 25.7 s |
| touch-dependents | touches every Swift file of the targets that depend, directly or not, on an edited target | 16 of 16 | 10.8 s | 30.7 s |
| touch-tests | touches every Swift file under `Tests/` | 16 of 16 | 15.3 s | 25.4 s |
| clean | deletes the build folder | reference | 23.0 s | 23.6 s |
| touch-all | touches every Swift file | 16 of 16 | 25.9 s | 28.7 s |

Older build system (`--build-system native`), judged against its own clean
build, 16 edits each:

| Strategy | Agrees with clean | Median build | Longest build |
|---|---|---|---|
| native-incremental | 16 of 16 | 2.2 s | 6.4 s |
| native-clean | reference | 19.8 s | 20.9 s |

The two build systems' clean builds give the same failing tests on every
edit, and those are the Phase 0 witnesses.

For scale: a build with nothing to do took 1.3 seconds (0.7 with native), and
a clean build of the unedited commit 23.5 (20.1). The median test run was 16.0
seconds over the 96 default-build-system trials and 13.6 over the 32 native
ones.

### The two disagreements

| Edit | Declaration | Clean build | Incremental build |
|---|---|---|---|
| #888 | `_spanwiseZip`, `@_alwaysEmitIntoClient` | 2 of 58 tests fail | 0 of 58 fail |
| #845 | `ContainerIterator.skip(by:)`, `@_alwaysEmitIntoClient` | 1 of 58 tests fails | 0 of 58 fail |

Both are in the same direction: the bug is back in the source, and the tests
pass. For a mutation tool that is a mutant reported as survived that was
never run.

The same two edits disagree with the flag, and a clean build with the flag
gives the ordinary clean result for both (the two supplementary trials). So
the flag changes neither the right answer nor the wrong one.

Not every `@_alwaysEmitIntoClient` edit disagreed (2 of 5), and no
`@inlinable` edit did (0 of 7). Why three of the five came out right was not
investigated: the build log does not say which files were recompiled.

### Observations

- **A clean build is cheaper than touching everything** (23.0 against 25.9
  seconds), so touch-all has no use.
- **touch-dependents costs more than a clean build when the edit is low in
  the graph.** For the two edits that touch the bottom utility target (#880,
  #885) it took 29.5 and 30.7 seconds, against 23.0 and 22.7 clean.
- **touch-tests agreed here but has a gap in principle.** A library target
  that inlined the edited body and is called by the tests would stay stale.
  Whether any of the 16 edits has that shape was not checked.

## Experiment 2: a runtime switch on the stale function

`switch_probe.py` rewrites `_spanwiseZip` so that the #888 bug is selected by
an integer read from the environment once:

```swift
@usableFromInline
internal let __telltaleActiveMutant: Int = Int(ProcessInfo.processInfo.environment["TELLTALE_ACTIVE_MUTANT"] ?? "") ?? 0
…
self.index(pi, offsetBy: (__telltaleActiveMutant == 1 ? c : ca - a.count))
```

Each row runs the 58 tests of `ContainersTests` twice. "On" means exactly the
two tests known to catch this bug fail. "Off" means none fail.

| Case | Build system | Switch declared | Build | No mutant selected | Mutant 1 selected | |
|---|---|---|---|---|---|---|
| No build folder | Swift Build | `@usableFromInline internal` | 23.3 s | off | on | correct |
| No build folder | Swift Build | `public` | 22.4 s | off | on | correct |
| No build folder | Swift Build | `internal` | fails | | | does not compile |
| On top of an uninstrumented build folder | Swift Build | `@usableFromInline internal` | 20.4 s | off | on | correct |
| On top of an uninstrumented build folder | native | `@usableFromInline internal` | 5.6 s | off | on | correct |

The `internal` case fails as Swift's rules say it must:

```
error: let '__telltaleActiveMutant' is internal and cannot be referenced from an '@_alwaysEmitIntoClient' function
```

Instrumenting on top of an existing build folder came out right, and with
Swift Build took nearly as long as a clean build. A likely reason is that
adding the switch adds a declaration to the module, which changes what the
build system sees as the module's interface. That was not verified. The rows
are in-place rebuilds; a tool that copies the project and its build folder
to a new path was not tried.

The stale case needs an edit that changes a body and nothing else, and reusing
an instrumented build gives exactly that:

| Renumber the switch from 1 to 2 in a build instrumented with mutant 1, rebuild on top | Build | Mutant 1 selected | Mutant 2 selected | |
|---|---|---|---|---|
| Swift Build | 7.2 s | on | off | **wrong** |
| native | 2.2 s | off | on | correct |
| Reference: the renumbered source built from no build folder, either build system | | off | on | |

Before renumbering, selecting 1 turned the mutant on under both build
systems, as it should. After renumbering under Swift Build the source says
mutant 2 and the tests still answer to mutant 1. A tool that keeps
instrumented sandboxes between runs, and whose mutant numbers shift when the
set of mutants changes, would attribute a kill to the wrong mutant and report
the right one as survived.

## Experiment 3: the smallest package that shows it

`minimal_repro.py` writes a library with one function and a test that checks
its result. It builds, edits the function so the test must fail, builds again
on top, and runs the test. Each run is read from its output: one test
executed, and either no failure or the expected assertion.

| Declaration edited | Swift Build, incremental | native, incremental | After touching the test file | After a clean build |
|---|---|---|---|---|
| plain `public func` | correct | correct | fails as it should | fails as it should |
| `@inlinable public func` | correct | correct | fails as it should | fails as it should |
| `@_alwaysEmitIntoClient public func` | **stale** | correct | fails as it should | fails as it should |
| `@_transparent public func` | **stale** | **stale** | fails as it should | fails as it should |
| default argument of a `public func` | correct | correct | fails as it should | fails as it should |

So the problem is not specific to swift-collections, and the older build
system has it too for `@_transparent`. These are debug builds. Optimized
builds were not tested, and there `@inlinable` bodies are also expected to be
copied into callers.

The package is small enough to attach to an upstream bug report.

## Cost model for a pull request

This is arithmetic on the medians above, not a measurement. It assumes a PR
that yields 30 mutants in swift-collections, and that each mutant needs one
run of the affected tests at the 16.0-second median.

| Approach | Builds | Build time | Agreed with clean here |
|---|---|---|---|
| Rebuild per mutant, incremental | 30 × 6.7 s | about 3 min | no (14 of 16) |
| Rebuild per mutant, touch-dependents | 30 × 10.8 s | about 5 min | yes (16 of 16) |
| Rebuild per mutant, clean | 30 × 23.0 s | about 12 min | reference |
| Runtime switch, one clean build | 1 × 23 s or more | not measured for 30 | one mutant, by hand |

Test time is about 8 minutes in every row (30 × 16.0 s), unless tests are
selected more narrowly.

The switch row is the weakest. The 23.3-second build held one hand-written
mutant. How build time grows with 30 switches, and whether generated switches
behave like the hand-written one, was not measured.

## Limits

- One package, one machine, one toolchain, debug builds only.
- The 16 edits are bugs that tests are already known to catch, and only the
  test targets holding those tests were run. This shows that stale results
  happen. It does not estimate how often they would for generated mutants,
  and a wrong result in another test target would not have been seen.
- "16 of 16" is agreement on these edits. For touch-dependents there is an
  argument that it is always enough (a copy of a body can only sit in a target
  that depends on the one declaring it), but nothing here tests that argument:
  the build log does not show what was recompiled, the target graph comes from
  `swift package describe`, which takes no traits, and no edit was built to
  have a stale intermediate library.
- The explanations offered for why a case is or is not stale are inferences
  from which tests failed. No compiler or build-system trace was read.
- The switch in experiment 2 was written by hand for one function and one
  mutant. It shows the approach is viable on the hardest case found, not that
  any tool's generated switches are correct or fast.
- Edits to something other than a function or property body (a stored
  property's initial value, a global, an enum raw value) were not tested.
- The label scan in `edits.json` is line-based, as described above.

## Recommendation

1. Build mutants behind a runtime switch from an empty build folder. Declare
   the switch `public` or `@usableFromInline`.
2. Record that a selected mutant's code actually ran. A mutant that was
   selected and never ran is never reported as survived. Two of the surveyed
   tools record this (`TOOLS-SURVEY.md`). It guards against the false
   survivor. It does not guard against the renumbered case in experiment 2,
   where a different mutant's code runs; only point 4 does.
3. For fail-before and for any mutant that cannot be put behind a switch,
   delete the build folder before building. Treat touch-dependents as a later
   optimisation, and keep a mode that checks it against a clean build.
4. Do not build on top of an instrumented build folder, and do not depend on
   `--build-system native`.
5. Next: a hands-on trial of SwiftMutator on swift-collections, checking the
   points at the end of `TOOLS-SURVEY.md`. `PLAN.md` asked whether a tool with
   a runtime switch avoids the problem; this step answered it for a
   hand-written switch only, and the trial answers it for a real tool.

Whether to report the stale build upstream is for the owner to decide.

## Corrections after review

A review of the first version of this step found problems that were fixed
before this report was finalised:

- The harness judged agreement by comparing lists of failed tests, so two
  empty or partial runs could have counted as agreeing. It now compares every
  test's outcome and treats an incomplete run as unknown. The outcomes of the
  trials already run were read back from their saved xUnit files. Their exit
  codes had not been recorded and are null in `results.jsonl`. No judgement
  changed.
- touch-dependents left out an edited target that itself depends on another
  edited target. That affected #880 and #885, which were rerun with the
  corrected list. Both agreed before and after; their build times rose from
  25.8 and 27.0 to 29.5 and 30.7 seconds.
- Both probes took a test run's exit code or bare failure list as the result.
  They now check that the run was complete and that the failure is the
  expected one, and were rerun. No result changed.
- `run-manifest.json` was written, and the earlier records stamped with its
  configuration id, after those trials ran. They were run in one session
  under that configuration, but the stamp is not independent evidence of it.

## Reproducing

```sh
python3 experiments/phase1/rebuild.py prepare    # three clean builds, snapshots
python3 experiments/phase1/rebuild.py edits      # only to rebuild edits.json
python3 experiments/phase1/rebuild.py control
python3 experiments/phase1/rebuild.py run
python3 experiments/phase1/rebuild.py run --strategy native-incremental --strategy native-clean
python3 experiments/phase1/rebuild.py run --strategy no-incremental-imports-clean --edit 888 --edit 845
python3 experiments/phase1/rebuild.py collect
python3 experiments/phase1/rebuild.py report
(cd experiments/phase1 && python3 switch_probe.py && python3 minimal_repro.py)
```

Needs the swift-collections clone from Phase 0 under `.work/repos/`, and an
APFS volume for the snapshots. `rebuild.py` imports the process and xUnit
helpers from `experiments/phase0/harness.py`. `TELLTALE_JOBS` sets the build
jobs and, for `rebuild.py` and `switch_probe.py`, the test workers (default
4). `minimal_repro.py` runs its single test without that setting.

Files:

- `run-manifest.json`: toolchain, commit, flags, and the clean and no-op build
  times of the unedited commit.
- `edits.json`: the 17 candidate edits, by reference to upstream commits.
- `control.json`: the test run on the unedited commit.
- `results.jsonl`: one record per trial of experiment 1.
- `switch-probe.json`, `minimal-repro.json`: the records of experiments 2 and 3.
- `TOOLS-SURVEY.md`: what four existing tools do about all this, from reading.
