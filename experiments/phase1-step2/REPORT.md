# Phase 1, step 2: SwiftMutator on swift-collections

Run on 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64, four build
jobs, one mutant at a time. Tool: `Joseph-Cursio/SwiftMutator` at `29ed9407`,
built in release mode. The checks and the decision rule were fixed in
`PROTOCOL.md` before the tool was run.

## Result

**All five deciding checks pass. By the rule in the protocol, the engine
wraps SwiftMutator.**

| Check | Result | Evidence |
|---|---|---|
| M1. The known stale case | pass | The `@_alwaysEmitIntoClient` mutant that a hand check catches is reported killed with `activated: true`, from no build folder and with a build folder present (runs A and B) |
| M2. Nothing is lost | pass | 4 of 4 and 27 of 27 planned mutants have a result with `--skip-coverage`. With coverage on, the same: none missing |
| M3. Traits reach every invocation | pass | The tool's baseline and a mutant's run execute 58 tests, as a run by hand with traits does. Without traits that filter runs 0 |
| M4. Outcomes are told apart | pass | 70 of 70 result lines fall in exactly one class from the file alone. 3 of the 6 classes were observed |
| M5. Verdicts hold up by hand | pass | 5 of 5 hand checks agree with the tool |

What this covers is narrow: one package, two merged PRs, 31 different
mutants, XCTest targets, debug builds, one worker. See "Limits".

## What was run

Each run is `swift-mutator run --since <base> --changed-lines --workers 1`
on the PR's merge commit, with a configuration that passes the three package
traits, `-j 4` and a test filter. `runs.json` holds every mutant of every
run.

| Run | PR | Project folder held | Coverage step | Other flags | Mutants | Killed | Survived | Wall time |
|---|---|---|---|---|---|---|---|---|
| A | #888 | no build folder | off | | 4 | 4 | 0 | 45.0 s |
| B | #888 | a build folder from the unmutated commit | off | | 4 | 4 | 0 | 42.2 s |
| C | #888 | the same build folder | off | keep all logs, do not stop at the first failed test | 4 | 4 | 0 | 46.4 s |
| D | #888 | no build folder | on | keep all logs | 4 | 4 | 0 | 81.6 s |
| E | #885 | no build folder | off | keep all logs | 27 | 15 | 12 | 321.3 s |
| F | #885 | no build folder | on | keep all logs | 27 | 15 | 12 | 364.2 s |

Every surviving mutant has `activated: true`. No mutant in any run came back
not activated, timed out, or failed to compile.

The test filter was `ContainersTests` for #888 and `BitCollectionsTests` for
#885, the targets their test files belong to.

## M1: the case that went stale in step 1

The change of #888 is two lines in `_spanwiseZip`, an
`@_alwaysEmitIntoClient` function. Step 1 showed that a rebuild after an edit
to this body can leave the tests passing. The tool makes four mutants there:

| Mutant | Runs A, B, D | Run C |
|---|---|---|
| line 61, `-` to `+` | killed, a test failed | killed, the tests crashed |
| line 61, ternary swapped | killed, a test failed | killed, a test failed |
| line 62, `-` to `+` | killed, a test failed | killed, the tests crashed |
| line 62, ternary swapped | killed, a test failed | killed, a test failed |

The first one was applied by hand and built from no build folder: 2 of 58
tests fail, the two Phase 0 witnesses. The tool reports it killed in every
run, with its code recorded as having run.

In run B the project folder held a build of the unmutated source, which the
tool copies along with the project. The result was the same, and the tool's
build took as long as without it (21.7 against 22.4 seconds), so there is no
sign that the copied build was reused. What the tool would do with a build
folder it could reuse was not seen.

## M3: traits

`ContainersTests` is compiled only with a trait that is off by default: a
hand run of that filter executes 58 tests with the traits and 0 without. The
tool's baseline executes 58, and so does a mutant's run that goes to the end
(run C). For #885 the baseline executes 129, as the hand baseline does.

Traits are passed as test arguments in the configuration file. The tool has
no setting of its own for them, and needed none.

## M4: what the results file says

Classes, from `outcome`, `activated` and nothing else:

| Class | Result lines, of 70 |
|---|---|
| killed, a test failed | 44 |
| killed, the tests crashed | 2 |
| survived, its code ran | 24 |
| its code did not run | 0, not observed |
| timed out | 0, not observed |
| did not compile | 0, not observed |

The three classes that were not observed are described in the tool's
documentation, and this trial says nothing about whether they are reported
correctly. In particular, no run met a mutant that breaks the shared build,
so what the tool does then is still known from reading only.

## M5: hand checks

Each hand check applies one mutation to a clean checkout, builds from no
build folder, runs the same tests and is held to step 1's completeness rule
(`hand-checks.jsonl`, `hand-baselines.json`).

| Mutant | Tool | By hand |
|---|---|---|
| #888, `Container+SpanwiseZip.swift:61`, `-` to `+` | killed | caught: 2 of 58 fail |
| #885, `BitSet.Counted.swift:925`, `self.count == c` to `true` | survived | not caught: 0 of 129 fail |
| #885, `BitSet.Counted.swift:925`, `self.count == c` to `false` | killed | caught: 2 of 129 fail |
| #885, `BitSet.Counted.swift:925`, `false` to `true` | killed | caught: 2 of 129 fail |
| #885, `BitSet.Counted.swift:1004`, `self.count <= c` to `true` | survived | not caught: 0 of 129 fail |

The four #885 mutants are the first two killed and the first two survived in
the order the protocol fixed.

## Time

Run E, 27 mutants on the changed lines of #885, 321.3 seconds in all:

| Part | Time |
|---|---|
| The tool's one build and baseline test run | 41.7 s, of which the build 23.9 s |
| 15 killed mutants | 6.5 to 6.8 s each |
| 12 surviving mutants | 13.3 to 13.8 s each |
| All 27 mutants | 262.5 s, 9.7 s per mutant |

A killed mutant stops at its first failed test. A survivor has to run every
test, so it costs twice as much here. A change with weak tests takes longer
to check than one with strong tests.

For scale, step 1's arithmetic for rebuilding from a clean build folder per
mutant is 27 × 23.0 s = 621 s of build before any test runs. The tool's
whole run, tests included, took about half of that.

The coverage step added 36.6 seconds to #888 and 42.9 to #885 and changed no
result.

## What a wrapper has to know

Observed in these runs:

- **How a mutant was killed is not stable.** The same two mutants are "a
  test failed" in runs A, B and D and "the tests crashed" in run C. The tool
  runs a target's tests in one process, so with stopping at the first
  failure it ends at the failed assertion, and without it goes on to a test
  that crashes. The hand check, which runs each test in its own process,
  shows both tests as failed. Killed or not killed was the same in all four
  runs. A receipt can rely on that and not on the kind.
- **The list of killing tests is cut short by default.** With stopping at
  the first failure, the line-61 ternary mutant names one failed test in run
  A and two in run B.
- **A test filter changes how mutants are run.** The tool says that with a
  filter in the test arguments it runs each mutant through `swift test`,
  which it estimates at about a second more per mutant.
- **It writes beside and inside the project.** `run` leaves
  `<project>_mutated.noindex` (627 MB after run F), `<project>_muter_logs`
  and a lock file beside the project. `mutate-without-running` also writes
  `muter-mappings.json` into the project folder itself and a
  `<project>_plan.noindex` beside it. A wrapper should give it a scratch
  copy, or clean up.
- **The results file is not fit to publish as it is.** Its header names the
  machine and holds absolute paths. `runs.json` here is a reduction.
- **A mutant's column is not always where its text starts.** On line 925 the
  comparison starts at column 33; "replaced with true" is reported at 33 and
  "replaced with false" at 48. Lines are right in every case seen.
- **Listing mutants is cheap.** `mutate-without-running --skip-coverage`
  took 2 seconds and needs no build. Its list matched the results of the
  run that followed, mutant for mutant, in all six runs. A wrapper can use
  it as the denominator and check that nothing is missing.
- **Mutant identifiers come from the mutant's place and operator**, such as
  `Container+SpanwiseZip_d500e3cde9660cf1_ChangeArithmeticOperator_61_56_2374`,
  not from a position in a list.

From the documentation, not tested: with coverage on, a mutant in code that
no test runs is never made and appears in no report. Neither PR here had
such a line. Until that is tested, a wrapper runs with `--skip-coverage`, so
that such mutants are made and come back as not activated.

## The survivors in #885

12 of the 27 mutants on the lines that #885 changed survive, and two of them
were confirmed by hand. That is the kind of finding the tool is for, on a
fix that was reviewed and merged.

It is not yet a statement about the tests. The two confirmed survivors
replace a comparison of counts in a `guard … else { return false }`. If that
guard only saves work and never changes the answer, no test could tell the
mutant from the original. Whether it does was not examined. A receipt will
need a way to say "survived" without implying "the tests are missing
something".

## Limits

- One package, two PRs, 31 different mutants, five hand checks.
- Both test targets are XCTest. Swift Testing tests were not exercised.
- One worker, debug builds, SwiftPM only, macOS only.
- The tool has no release. This is one commit of a tool that changes often.
- Three of six outcome classes were not observed, and neither was a shared
  build that fails.
- The second starting state in M1 turned out not to test reuse of a build
  folder, since the tool's copy was built in full.
- Run C differs from run B in two flags, not one.

## Decision and next step

Wrap SwiftMutator, with these terms taken from `PLAN.md`'s rules:

1. The wrapper lists the mutants first (`mutate-without-running
   --skip-coverage`) and treats that list as the denominator. A listed mutant
   with no result is "not determinable".
2. It runs the tool with `--skip-coverage` on a scratch copy that has no
   build folder.
3. It reads `outcome` and `activated` only. Killed needs `activated: true`.
   `passed` with `activated: true` is survived. `passed` without it is never
   survived.
4. It checks the tool's baseline against a run of its own: the same tests,
   all passing.
5. It keeps the tool's commit pinned and records it in the receipt.

Open, for the wrapper's own tests: a mutant in code no test reaches, a
mutant that does not compile, a timeout, and a target with Swift Testing
tests.

## Reproducing

```sh
git clone https://github.com/Joseph-Cursio/SwiftMutator.git .work/tools/SwiftMutator
(cd .work/tools/SwiftMutator && git checkout 29ed9407 && swift build -c release -j 4 --product swift-mutator)
git clone .work/repos/swift-collections .work/trial/swift-collections

# In .work/trial/swift-collections, at the PR's merge commit, with a
# configuration file like the one in runs.json's flags:
swift-mutator mutate-without-running --since <base> --changed-lines --skip-coverage --skip-update-check -c <config>
swift-mutator run --since <base> --changed-lines --skip-coverage --skip-update-check --workers 1 -c <config>

python3 experiments/phase1-step2/trial.py baseline --commit <merge commit> --targets <test target>
python3 experiments/phase1-step2/trial.py hand --commit <merge commit> --targets <test target> \
    --file <path> --line <n> --column <n> --before=<text> --after=<text>
python3 experiments/phase1-step2/trial.py collect
```

The configuration file:

```yaml
executable: /usr/bin/swift
arguments:
- test
- --traits
- UnstableHashedContainers,UnstableContainersPreview,UnstableSortedCollections
- -j
- "4"
- --filter
- ^(ContainersTests)\.
```

Files:

- `PROTOCOL.md`: the checks and the decision rule, written first.
- `runs.json`: the six runs, reduced from the tool's results files.
- `hand-baselines.json`, `hand-checks.jsonl`: the unmutated runs and the five
  hand checks.
- `trial.py`: the hand-check and reduction helpers.
