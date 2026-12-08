# Phase 1, step 1: which rebuild can the engine trust?

Run on 2026-12-08. Swift 6.4.2 (Xcode 27.2), macOS 27.2, arm64, four build
jobs and four test workers throughout.

## Result

**After a source edit, only a build that starts with no build folder, or one
that is forced to recompile every target depending on the edited one, gave
the same test results as a clean build every time.** A plain incremental
`swift build` did not: it was wrong for 2 of 16 real edits, and both times the
error was a test that passed when it should have failed.

What this means for the engine:

1. **Mutants go behind a runtime switch**, compiled once from an empty build
   folder. That is one 23-second build for any number of mutants. Rebuilding
   per mutant costs a median of 7 seconds each the unsound way and 11 to 23
   the sound ways. The switch has to be declared `@usableFromInline`.
2. **Any step that edits source and rebuilds deletes the build folder
   first.** That covers the fail-before revert and any mutant that cannot be
   put behind a switch. On swift-collections it costs 23 seconds.
3. **An instrumented build is never rebuilt on top of.** Re-instrumenting
   into an existing instrumented build produced a mutant that answered to the
   wrong number.
4. **The older build system is not a way out.** `--build-system native` got
   all 16 edits right, and faster, but it is deprecated and it goes stale on
   `@_transparent` functions.

## What was measured

Three experiments, each with its own script in this folder.

| Script | Question | Size |
|---|---|---|
| `rebuild.py` | After an edit, which rebuild gives the test results of a clean build, and how long does each take? | 16 edits, 8 strategies, 128 trials |
| `switch_probe.py` | Does a hand-written runtime switch work on a function whose edit went stale? | 6 cases |
| `minimal_repro.py` | Does the problem show in a two-target package, and for which kinds of declaration? | 5 kinds, 2 build systems |

## Experiment 1: rebuild strategies

**Edits.** Each edit puts back a bug that a merged swift-collections PR
fixed, by applying the PR's source change in reverse on one fixed commit
(`1fafba0208`). Phase 0 had 17 such PRs whose tests caught the reverted fix;
16 apply in reverse on that commit. They are real bugs with known tests that
catch them.

| The edit changes | Edits |
|---|---|
| a body marked `@_alwaysEmitIntoClient` | 5 (#888, #885, #869, #845, #817) |
| a body marked `@inlinable` and nothing stronger | 7 (#884, #880, #879, #878, #873, #858, #846) |
| neither | 4 (#887, #886, #870, #847) |

The labels come from a line-based scan of the declarations each edit touches
(`edits.json`). No result depends on them.

**Trial.** Restore the sources and their modification times, restore a
snapshot of a build folder built from the unedited commit, apply the edit,
run the strategy, build, run the tests of the test targets that hold the
Phase 0 witnesses, and record which fail. The snapshot is an APFS clone, so
every trial starts from the same state.

**Judgement.** A strategy is sound for an edit if exactly the same tests fail
as after a clean build of the same edited source.

### Soundness and cost

Default build system (Swift Build):

| Strategy | What it does before `swift build` | Sound | Median build | Longest build |
|---|---|---|---|---|
| incremental | nothing | **14 of 16** | 6.7 s | 26.1 s |
| no-incremental-imports | nothing; all builds pass `-Xswiftc -disable-incremental-imports` | **14 of 16** | 6.6 s | 25.7 s |
| touch-dependents | touches every Swift file of the targets that depend, directly or not, on the edited target | 16 of 16 | 10.8 s | 27.0 s |
| touch-tests | touches every Swift file under `Tests/` | 16 of 16 | 15.4 s | 25.4 s |
| clean | deletes the build folder | reference | 23.0 s | 23.6 s |
| touch-all | touches every Swift file | 16 of 16 | 25.9 s | 28.7 s |

Older build system (`--build-system native`), judged against its own clean
build:

| Strategy | Sound | Median build | Longest build |
|---|---|---|---|
| native-incremental | 16 of 16 | 2.3 s | 6.4 s |
| native-clean | reference | 19.8 s | 20.9 s |

The two build systems' clean builds agree with each other on every edit, and
both agree with the Phase 0 witnesses.

For scale: a build with nothing to do takes 1.3 seconds (0.7 with native), and
a test run of the affected targets takes a median of 14 seconds.

### The two failures

| Edit | Function | Clean build | Incremental build |
|---|---|---|---|
| #888 | `_spanwiseZip`, `@_alwaysEmitIntoClient` | 2 of 58 tests fail | 0 fail |
| #845 | `ContainerIterator.skip(by:)`, `@_alwaysEmitIntoClient` | 1 of 58 tests fails | 0 fail |

Both are in the same direction: the bug is back in the source, and the tests
pass. For a mutation tool that is a mutant reported as survived that was
never run.

Not every `@_alwaysEmitIntoClient` edit went stale (2 of 5), and no
`@inlinable` edit did (0 of 7). Experiment 3 shows the same for a single
`@inlinable` function, which is consistent with a debug build calling the
library's copy of such a function and not a copy of its own. Why three of the five `@_alwaysEmitIntoClient` edits
came out right was not investigated. The build log does not say which files
were recompiled.

### Observations

- **The compiler flag does nothing here.** `-disable-incremental-imports`
  turns off the Swift driver's cross-module incremental logic. It gave the
  same two wrong results, in the same time.
- **A clean build is cheaper than touching everything** (23.0 against 25.9
  seconds), so touch-all has no use.
- **touch-tests is sound here but not in principle.** A library target that
  inlined the edited body and is called by the tests would stay stale. None
  of the 16 edits has that shape.
- **touch-dependents is sound in principle** as long as the target graph is
  right, because a copy of a body can only sit in a target that depends on
  the one that declares it. It is also the only strategy whose cost depends
  on where the edit is: an edit in the bottom utility target (#880, #885)
  costs as much as a clean build.

## Experiment 2: a runtime switch on the stale function

`switch_probe.py` rewrites `_spanwiseZip` so that the #888 bug is selected by
an integer read from the environment once:

```swift
@usableFromInline
internal let __telltaleActiveMutant: Int = Int(ProcessInfo.processInfo.environment["TELLTALE_ACTIVE_MUTANT"] ?? "") ?? 0
…
self.index(pi, offsetBy: (__telltaleActiveMutant == 1 ? c : ca - a.count))
```

| Case | Build | Tests failing, switch off | Tests failing, switch on |
|---|---|---|---|
| No build folder, Swift Build | 23.4 s | 0 | 2 (correct) |
| On top of an uninstrumented build folder, Swift Build | 20.2 s | 0 | 2 (correct) |
| On top of an uninstrumented build folder, native | 5.3 s | 0 | 2 (correct) |
| Switch declared without `@usableFromInline` | fails | | |

The last case fails to compile, as expected:

```
error: let '__telltaleActiveMutant' is internal and cannot be referenced from an '@_alwaysEmitIntoClient' function
```

The second case is worth a note. Instrumenting on top of an existing build
folder came out right, and took nearly as long as a clean build. Adding the
switch adds a declaration to the module, and that change to the module's
interface makes the build system recompile the modules that use it. The
stale case needs an edit that changes a body and nothing else.

That is exactly what happens when an instrumented build is reused:

| Case | Build | Tests failing, mutant 1 selected | Tests failing, mutant 2 selected |
|---|---|---|---|
| Instrumented build of mutant 1, switch renumbered to 2 in the source, Swift Build | 7.5 s | 2 (**wrong**) | 0 (**wrong**) |
| Same, native | 2.0 s | 0 | 2 (correct) |

After the rebuild the source says mutant 2 and the test module still answers
to mutant 1. A tool that keeps instrumented sandboxes between runs, and whose
mutant numbers shift when the set of mutants changes, would attribute a kill
to the wrong mutant and report the right one as survived.

## Experiment 3: the smallest package that shows it

`minimal_repro.py` writes a library with one function, a test that checks its
result, builds, edits the function so the test must fail, builds again on
top, and runs the test.

| Declaration edited | Swift Build, incremental | native, incremental | After touching the test file | After a clean build |
|---|---|---|---|---|
| plain `public func` | correct | correct | correct | correct |
| `@inlinable public func` | correct | correct | correct | correct |
| `@_alwaysEmitIntoClient public func` | **stale** | correct | correct | correct |
| `@_transparent public func` | **stale** | **stale** | correct | correct |
| default argument of a `public func` | correct | correct | correct | correct |

So the problem is not specific to swift-collections, and the older build
system has it too for `@_transparent`. These are debug builds. In an optimized
build `@inlinable` bodies are also copied into callers, and that was not
tested.

The package is small enough to attach to an upstream bug report.

## Cost model for a pull request

Using the medians above, for a PR that yields 30 mutants in one target of
swift-collections:

| Approach | Builds | Build time | Sound |
|---|---|---|---|
| Rebuild per mutant, incremental | 30 | about 3 min | no |
| Rebuild per mutant, touch-dependents | 30 | about 5 min | yes, on this evidence |
| Rebuild per mutant, clean | 30 | about 12 min | yes |
| Runtime switch, one clean build | 1 | 23 s | yes |

Test time is the same in every row: one run of the affected tests per mutant,
a median of 14 seconds here, so about 7 minutes for 30 mutants unless tests
are selected more narrowly.

## Limits

- One package, one machine, one toolchain, debug builds only.
- 16 edits. "16 of 16" for touch-dependents is an observation, backed by an
  argument, not a proof.
- Tests were scoped to the targets holding the known witnesses. A wrong result
  in another test target would not have been seen.
- The switch in experiment 2 was written by hand for one function. It shows
  the approach is viable on the hardest case found, not that any tool's
  generated switch is correct.
- Edits to something other than a function body (a stored property's initial
  value, a global, an enum raw value) were not tested.

## Recommendation

1. Build mutants behind a runtime switch from an empty build folder. Declare
   the switch `@usableFromInline`.
2. Record that a switched-on mutant's code actually ran. A mutant that was
   selected and never ran is "not determinable", not "survived". Two of the
   surveyed tools do this (`TOOLS-SURVEY.md`). It guards against the false
   survivor. It does not guard against the renumbered case in experiment 2,
   where a different mutant's code runs; only point 4 does.
3. For fail-before and for any mutant that cannot be put behind a switch,
   delete the build folder before building. Treat touch-dependents as a later
   optimisation, and keep a mode that checks it against a clean build.
4. Do not build on top of an instrumented build folder, and do not depend on
   `--build-system native`.
5. Next: a hands-on trial of SwiftMutator on swift-collections, checking the
   four points at the end of `TOOLS-SURVEY.md`. It already does 1 and 2.

Whether to report the stale build upstream is for the owner to decide.

## Reproducing

```sh
python3 experiments/phase1/rebuild.py edits      # only to rebuild edits.json
python3 experiments/phase1/rebuild.py prepare    # three clean builds, snapshots
python3 experiments/phase1/rebuild.py run
python3 experiments/phase1/rebuild.py run --strategy native-incremental --strategy native-clean
python3 experiments/phase1/rebuild.py collect
python3 experiments/phase1/rebuild.py report
python3 experiments/phase1/switch_probe.py
python3 experiments/phase1/minimal_repro.py
```

Needs the swift-collections clone from Phase 0 under `.work/repos/`, and an
APFS volume for the snapshots. `rebuild.py` imports the process and xUnit
helpers from `experiments/phase0/harness.py`.

Files:

- `edits.json`: the 17 candidate edits, by reference to upstream commits.
- `results.jsonl`: one record per trial of experiment 1.
- `switch-probe.json`, `minimal-repro.json`: the records of experiments 2 and 3.
- `TOOLS-SURVEY.md`: what four existing tools do about all this, from reading.
