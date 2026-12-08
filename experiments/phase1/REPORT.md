# Phase 1, step 1: which rebuild can the engine trust?

Run on 2026-12-08 and 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1,
arm64. Builds used four jobs. The configuration is in `run-manifest.json`.

## Result

**A plain incremental `swift build` after a source edit cannot be trusted.**
On 16 real edits to swift-collections it gave test results different from a
clean build for 2. Both times a test passed that should have failed. A
two-target package reproduces it.

What else was tried, on the same 16 edits:

- Passing `-disable-incremental-imports` did not help: 14 of 16, wrong on the
  same two.
- Touching files before the build agreed with a clean build 16 of 16 times,
  whether the files touched were the tests, the targets that depend on the
  edited one, or everything.
- The older build system (`--build-system native`) agreed with its own clean
  build 16 of 16 times.

Agreement on 16 edits does not make a rebuild safe, and the recommendation
rests on more than those counts:

1. **Mutants go behind a runtime switch**, compiled once from an empty build
   folder. A hand-written switch for one mutant worked on the function that
   went stale. The switch has to be visible to inlinable code: `public` or
   `@usableFromInline`.
2. **Any step that edits source and rebuilds deletes the build folder
   first.** That covers the fail-before revert and any mutant that cannot be
   put behind a switch. It is the reference every other rebuild was judged
   against, and a build took 23 seconds on swift-collections.
3. **An instrumented build is never rebuilt on top of.** With the default
   build system, renumbering a switch in an already instrumented build and
   rebuilding left the tests answering to the old number.
4. **The older build system is not a way out.** It is deprecated, in the
   two-target package it goes stale on a `@_transparent` function, and why it
   came out right on the two edits that went stale under the default build
   system is not known (see "The older build system").

Touching every file of the targets that depend on the edited one is left as
a later optimisation. Its build was usually shorter than a clean one, but the
argument that it is always enough was not tested here (see "Limits").

## What was measured

Three experiments, each with its own script in this folder.

| Script | Question | Size |
|---|---|---|
| `rebuild.py` | After an edit, which rebuild gives the test results of a clean build, and how long does each take? | 16 edits, 9 strategies, 144 trials, and a control |
| `switch_probe.py` | Does a hand-written runtime switch work on a function whose edit went stale? | 7 cases, 18 test runs |
| `minimal_repro.py` | Does the problem show in a two-target package, and for which kinds of declaration? | 5 kinds, 2 build systems |

## Experiment 1: rebuild strategies

**Edits.** Each edit puts back a bug that a merged swift-collections PR
fixed, by applying the PR's source change in reverse on one fixed commit
(`1fafba0208`). Phase 0 had 17 such PRs whose tests caught the reverted fix;
16 apply in reverse on that commit. They are real bugs with known tests that
catch them.

| The edit touches a declaration marked | Edits |
|---|---|
| `@_alwaysEmitIntoClient` | 5 of 16 (#888, #885, #869, #845, #817) |
| `@inlinable` and nothing stronger | 7 of 16 (#884, #880, #879, #878, #873, #858, #846) |
| neither | 4 of 16 (#887, #886, #870, #847) |

These labels come from a line scan that takes the nearest declaration above
each changed line (`edits.json`). The scan does not check where a declaration
ends, and the declarations are not all functions: the marked one in #885 is a
computed property. No result depends on the labels.

**Trial.** Restore the sources and their modification times, restore a
snapshot of a build folder built from the unedited commit, apply the edit,
run the strategy, build, run the tests of the test targets that hold the
Phase 0 witnesses, and record every test's outcome. The snapshot is an APFS
clone, so every trial starts from the same state.

**Control.** On the unedited commit, 919 of 919 tests in the seven test
targets used here pass, under each build system (`control.json`). The control
also fixes the roster: which test cases exist in each target.

**Judgement.** A strategy agrees with its reference for an edit when the same
tests ran and each one passed, failed or was skipped exactly as in the
reference. The reference is a clean build of the same edited source under the
same flags and build system. A trial or reference is "unknown", and so is the
comparison, unless all of these hold:

- it built, and its test run did not time out;
- each results file holds the number of cases it declares;
- the cases that ran are exactly the control's cases for those targets;
- where the runner's exit status was recorded, it fits the results.

0 of the 144 trials are unknown under this rule. The exit status was recorded
for 19 of the 144; the first runs did not save it.

### Agreement and cost

Default build system (Swift Build), 16 edits each. Times are for the
`swift build` command alone.

| Strategy | What it does before `swift build` | Agrees with a clean build | Median build | Longest build |
|---|---|---|---|---|
| incremental | nothing | **14 of 16** | 6.65 s | 26.1 s |
| touch-dependents | touches every Swift file of the targets that depend, directly or not, on an edited target | 16 of 16 | 10.8 s | 31.0 s |
| touch-tests | touches every Swift file under `Tests/` | 16 of 16 | 15.35 s | 25.4 s |
| clean | deletes the build folder | reference, 16 trials | 23.0 s | 23.6 s |
| touch-all | touches every Swift file | 16 of 16 | 25.9 s | 31.0 s |

The same with `-Xswiftc -disable-incremental-imports` on every build:

| Strategy | Judged against | Agrees | Median build | Longest build |
|---|---|---|---|---|
| incremental with the flag | a clean build with the flag | **14 of 16** | 6.6 s | 25.7 s |
| clean with the flag | the ordinary clean build | 16 of 16 | 22.85 s | 23.6 s |

Older build system (`--build-system native`):

| Strategy | Judged against | Agrees | Median build | Longest build |
|---|---|---|---|---|
| native-incremental | native-clean | 16 of 16 | 2.25 s | 6.4 s |
| native-clean | reference, 16 trials | | 19.8 s | 20.9 s |

The two build systems' clean builds give the same outcomes on 16 of 16 edits,
and the tests that fail are the Phase 0 witnesses.

For scale: a build with nothing to do took 1.3 seconds (0.7 with native), and
a clean build of the unedited commit 23.5 (20.1). The median test run was 16.0
seconds over the 112 Swift Build trials and 13.65 over the 32 native ones.

### The two disagreements

| Edit | Declaration | Clean build | Incremental build |
|---|---|---|---|
| #888 | `_spanwiseZip`, `@_alwaysEmitIntoClient` | 2 of 58 tests fail | 0 of 58 fail |
| #845 | `ContainerIterator.skip(by:)`, `@_alwaysEmitIntoClient` | 1 of 58 tests fails | 0 of 58 fail |

Both are in the same direction: the bug is back in the source, and the tests
pass. For a mutation tool that is a mutant reported as survived that was
never run.

The same two edits disagree with the flag, and a clean build with the flag
gives the ordinary clean result on all 16. So the flag changes neither the
right answer nor the wrong one.

Not every `@_alwaysEmitIntoClient` edit disagreed (2 of 5), and no
`@inlinable` edit did (0 of 7). Why three of the five came out right was not
investigated. Swift Build's log does not say which files were recompiled.

### The older build system

The native build system's log does name the files it compiles. For #888 and
#845 it compiled the one edited library file, emitted the library's module
and linked the test bundle. It lists no test file. The tests then failed as
they should.

So for these two edits the right result did not need the test files to be
recompiled, at least under that build system. That does not fit the simple
account of the stale result ("the test module kept a copy of the old body"),
and this experiment cannot say what the right account is. It also means the
native 16 of 16 is not evidence that the native build system tracks this kind
of dependency. In the two-target package it does not, for `@_transparent`.

### Observations

- **A clean build is cheaper than touching everything** (23.0 against 25.9
  seconds), so touch-all has no use.
- **touch-dependents costs more than a clean build when the edit is low in
  the graph.** For the two edits that touch the bottom utility target (#880,
  #885) its build took 29.5 and 31.0 seconds, against 23.0 and 22.7 clean.
- **A shorter build did not make a shorter trial here.** Build plus test took
  a median of 36.75 seconds with touch-dependents and 36.8 with a clean
  build. Test times were not controlled, and they varied between runs of the
  same tests.
- **touch-tests agreed here but has a gap in principle.** A library target
  that holds a copy of the edited body and is called by the tests would stay
  stale. Whether any of the 16 edits has that shape was not checked.

## Experiment 2: a runtime switch on the stale function

`switch_probe.py` rewrites `_spanwiseZip` so that the #888 bug is selected by
an integer read from the environment once:

```swift
@usableFromInline
internal let __telltaleActiveMutant: Int = Int(ProcessInfo.processInfo.environment["TELLTALE_ACTIVE_MUTANT"] ?? "") ?? 0
…
self.index(pi, offsetBy: (__telltaleActiveMutant == 1 ? c : ca - a.count))
```

Each test run is the 58 tests of `ContainersTests` with one number selected,
and is held to the completeness rule of experiment 1. "On" means exactly the
two tests known to catch this bug fail, each on an assertion, and no test
process dies. "Off" means none fail. A case that builds has two runs in the
first table and five in the second: 18 runs in all, each with 58 of 58 cases.

| Case | Build system | Switch declared | Build | No mutant selected | Mutant 1 selected | |
|---|---|---|---|---|---|---|
| No build folder | Swift Build | `@usableFromInline internal` | 23.4 s | off | on | correct |
| No build folder | Swift Build | `public` | 22.5 s | off | on | correct |
| No build folder | Swift Build | `internal` | fails | not run | not run | does not compile |
| On top of an uninstrumented build folder | Swift Build | `@usableFromInline internal` | 21.5 s | off | on | correct |
| On top of an uninstrumented build folder | native | `@usableFromInline internal` | 5.9 s | off | on | correct |

The `internal` case fails as Swift's rules say it must:

```
error: let '__telltaleActiveMutant' is internal and cannot be referenced from an '@_alwaysEmitIntoClient' function
```

Instrumenting on top of an existing build folder came out right, and with
Swift Build took nearly as long as a clean build. Why was not established.
The rows are in-place rebuilds; a tool that copies the project and its build
folder to a new path was not tried.

The stale case needs an edit that changes a body and nothing else, and reusing
an instrumented build gives exactly that:

| Renumber the switch from 1 to 2 in a build instrumented with mutant 1, rebuild on top | Build | Mutant 1 selected | Mutant 2 selected | |
|---|---|---|---|---|
| Swift Build | 7.4 s | on | off | **wrong** |
| native | 2.2 s | off | on | correct |
| Reference: the renumbered source built from no build folder, either build system | | off | on | |

Before renumbering, selecting 1 turned the mutant on under both build
systems, as it should. After renumbering under Swift Build the source says
mutant 2 and the tests still answer to mutant 1. A tool that keeps
instrumented sandboxes between runs, and whose mutant numbers shift when the
set of mutants changes, would attribute a kill to the wrong mutant and report
the right one as survived.

This shows a wrong result when the instrumentation changes. Rebuilding on top
of an instrumented build whose source is unchanged was not tested.

## Experiment 3: the smallest package that shows it

`minimal_repro.py` writes a library with one function and a test that checks
its result. It builds, edits the function so the test must fail, builds again
on top, and runs the test. Each run is read from its output and exit status:
exactly the one test executed, and either it passed with status 0 or it
failed on the expected assertion with status 1.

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

## Cost for a pull request: a scenario, not a measurement

Assume a PR that yields 30 mutants in swift-collections, and that each mutant
needs one run of the affected tests at 16.0 seconds, the median over the 112
Swift Build trials. Build times are the medians above, for the `swift build`
command alone: deleting the build folder, reading the target graph and
touching files are not in them.

| Approach | Build commands | Build time | Agreed with clean here |
|---|---|---|---|
| Rebuild per mutant, incremental | 30 × 6.65 s | 200 s | no (14 of 16) |
| Rebuild per mutant, touch-dependents | 30 × 10.8 s | 324 s | yes (16 of 16) |
| Rebuild per mutant, clean | 30 × 23.0 s | 690 s | reference |
| Runtime switch, one clean build | 1 | not measured | one mutant, by hand |

Test time is 480 seconds in every row under that assumption (30 × 16.0 s).

The switch row has no number. The only instrumented builds measured held one
hand-written mutant (23.4 and 22.5 seconds from no build folder). How build
time grows with 30 switches, and whether generated switches behave like the
hand-written one, was not measured.

## Limits

- One package, one machine, one toolchain, debug builds only.
- The 16 edits are bugs that tests are already known to catch, and only the
  test targets holding those tests were run. This shows that stale results
  happen. It does not estimate how often they would for generated mutants,
  and a wrong result in another test target would not have been seen.
- "16 of 16" is agreement on these edits. For touch-dependents there is an
  argument that it is always enough (a copy of a body can only sit in a target
  that depends on the one declaring it), but nothing here tests that argument:
  Swift Build's log does not show what was recompiled, the target graph comes
  from `swift package describe`, which takes no traits, and no edit was built
  to have a stale intermediate library.
- No cause is established. The report says what was built and which tests
  then failed. No compiler or build-system trace was read, and the one log
  that names compiled files (native) does not fit the obvious explanation.
- Outcomes are compared per test as pass, fail or skip. How a test failed is
  not compared. #887's witness reports assertion failures and its process
  then dies on a signal, in every strategy.
- The runner's exit status is known for 19 of 144 trials. For the other 125,
  completeness rests on the results files: declared counts and the roster.
- The earlier trials were stamped with the configuration id after they ran
  (see "Corrections after review"), and the manifest does not record the
  exact command of each run.
- The trials ran in three batches over two days. Times from different
  batches sit in the same columns.
- The switch in experiment 2 was written by hand for one function and one
  mutant. It shows the approach is viable on the hardest case found, not that
  any tool's generated switches are correct or fast.
- Edits to something other than a function or property body (a stored
  property's initial value, a global, an enum raw value) were not tested.
- The label scan in `edits.json` is line-based, as described above.
- The harness is throwaway code. It takes a lock on its one checkout, checks
  snapshots and records against the configuration, and publishes results
  only when the matrix is whole, but it was not built to survive every way
  of being interrupted.

## Recommendation

These are the rules as `PLAN.md` now states them, with what each rests on.

1. Build mutants behind a runtime switch from an empty build folder. Declare
   the switch `public` or `@usableFromInline`. Evidence: one hand-written
   mutant. Before judging any mutant, check that the instrumented build with
   no mutant selected gives the results of the uninstrumented build.
2. Record whether the selected mutant's own code ran, and let that decide
   what may be said. A mutant whose code did not run is never survived. It is
   "not reached by any test" only from a fresh build, after a complete test
   run, with the record itself shown to work in that build; otherwise it is
   "not determinable". Two of the surveyed tools record activation
   (`TOOLS-SURVEY.md`). A record that only says some switch ran does not
   guard against the renumbered case in experiment 2, where a different
   mutant's code runs; naming the mutant by its content, and point 4, do.
3. For fail-before and for any mutant that cannot be put behind a switch,
   delete the build folder before building, and make sure it is the folder
   the tests are launched from. Treat touch-dependents as a later
   optimisation, and keep a mode that checks it against a clean build.
4. Do not build on top of an instrumented build folder, and do not depend on
   `--build-system native`.
5. Next: a hands-on trial of SwiftMutator on swift-collections, checking the
   points at the end of `TOOLS-SURVEY.md`. `PLAN.md` asked whether a tool with
   a runtime switch avoids the problem; this step answered it for a
   hand-written switch only, and the trial answers it for a real tool.

The stale build will be reported upstream after this step is merged. The
steps before filing are in `PLAN.md`.

## Corrections after review

This step was reviewed twice before it was merged. Everything below was
changed after the first version of the report.

**After the first review**

- The harness judged agreement by comparing lists of failed tests, so two
  empty or partial runs could have counted as agreeing. It was changed to
  compare every test's outcome and to treat an incomplete run as unknown. The
  outcomes of the trials already run were read back from their saved xUnit
  files. No judgement changed.
- touch-dependents left out an edited target that itself depends on another
  edited target. That affected #880 and #885, which were rerun. Both agreed
  before and after. Files touched went from 588 and 621 to 681 and 681,
  build time from 25.8 and 27.0 to 29.5 and 30.7 seconds, test time from
  19.2 and 11.2 to 22.5 and 13.3 seconds.
- Both probes took a test run's exit code or bare failure list as the result.
  They were changed to check the run and were rerun, which replaced their
  timings. No result changed.
- Added: two clean trials with the flag (#888, #845), the unedited control
  under both build systems, the `public` switch case, and in each
  renumbering case a check before renumbering and a clean reference.
- `rebuild.py edits` now pins the checkout to the stated commit, and a build
  folder that cannot be deleted stops the run.
- `run-manifest.json` was written, and the earlier records stamped with its
  configuration id, after those trials ran. They were run in one session
  under that configuration, but the stamp is not independent evidence of it.
- The cost table was relabelled as arithmetic and the switch row given no
  number. The plan's sentence that an uncovered line counts as survived was
  replaced.

**After the second review**

- "Complete" was still too weak: any non-empty parsed results counted. It
  now needs the declared case counts, the control's roster and, where
  recorded, a fitting exit status. All trials were judged again from their
  saved xUnit files. No judgement changed, and none is unknown.
- The control was run again so that it records the roster. 919 of 919 passed
  again under each build system.
- The flag's incremental strategy had been judged against the ordinary clean
  build. It is now judged against a clean build with the flag, which needed
  14 more trials. It is 14 of 16 either way.
- With touch-all, #885's trial touched a file that the edit deletes, which
  brought it back empty. The trial was rerun without that: 756 files in
  place of 757, build 31.0 seconds in place of 27.0, test 9.6 in place of
  9.1, same outcomes. #885 touch-dependents was rerun as well, though its
  list never held that file: build 31.0 in place of 30.7, test 13.4 in place
  of 13.3.
- Both probes were tightened again (roster, exit status, the kind of
  failure, the identity of the one test, a compiler error about the switch
  before saying "does not compile") and rerun. No result changed; the
  timings in experiment 2 are from this run.
- The harness now takes a lock, refuses a snapshot or record made under
  another configuration, removes a record before rerunning its trial, and
  writes `results.jsonl` only after the matrix is checked.
- The report said every other rebuild agreed with a clean build, which the
  flag's 14 of 16 contradicts. It said deleting the build folder is correct
  by construction. It offered causes for what it saw. All three were
  removed, the native log's contents were added, and medians are now shown
  exactly (6.65, not 6.7).
- In `PLAN.md`, the rule that a mutant whose code did not run is "not
  reached by any test" after a fresh build was given the further conditions
  it needs, and each rule now says what it rests on.

The exit status of 125 of the 144 trials was never recorded and is null in
`results.jsonl`.

## Reproducing

```sh
python3 experiments/phase1/rebuild.py prepare    # three clean builds, snapshots
python3 experiments/phase1/rebuild.py edits      # only to rebuild edits.json
python3 experiments/phase1/rebuild.py control
python3 experiments/phase1/rebuild.py run
python3 experiments/phase1/rebuild.py run --strategy no-incremental-imports --strategy no-incremental-imports-clean
python3 experiments/phase1/rebuild.py run --strategy native-incremental --strategy native-clean
python3 experiments/phase1/rebuild.py collect
python3 experiments/phase1/rebuild.py report
(cd experiments/phase1 && python3 switch_probe.py && python3 minimal_repro.py)
```

Needs the swift-collections clone from Phase 0 under `.work/repos/`, and an
APFS volume for the snapshots. `rebuild.py` imports the process helpers from
`experiments/phase0/harness.py`. `TELLTALE_JOBS` sets the build jobs and, for
`rebuild.py` and `switch_probe.py`, the test workers (default 4).
`minimal_repro.py` runs its single test without that setting.

Files:

- `run-manifest.json`: toolchain, commit, flags, and the clean and no-op build
  times of the unedited commit.
- `edits.json`: the 17 candidate edits, by reference to upstream commits.
- `control.json`: the test run on the unedited commit, with the roster.
- `results.jsonl`: one record per trial of experiment 1.
- `switch-probe.json`, `minimal-repro.json`: the records of experiments 2 and 3.
- `TOOLS-SURVEY.md`: what four existing tools do about all this, from reading.
