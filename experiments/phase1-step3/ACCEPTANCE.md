# Phase 1, step 3: what the wrapper has to reproduce

Written on 2026-12-09, before the wrapper existed. If an expectation below
turns out to be wrong, the report says so. It is not changed here after the
fact.

## What is being built

`telltale mutants`: the first code of the tool. It wraps SwiftMutator (the
commit the trial pinned, `29ed9407`) and reports, for the lines a change
added or changed, each mutant as killed, survived, not reached or not
determinable, by rule 2 of `PLAN.md`.

## How it differs from what the trial ran

The trial ran `swift-mutator run`. That command, when the shared build
fails, takes the mutant at fault out and builds again in the same copy,
which rule 4 forbids. The wrapper uses the tool's other path:

1. `mutate-without-running` writes the plan and a copy with every switch in
   it, and tests nothing.
2. `run-without-mutating` builds that copy once and tests it as it is. Its
   documentation says it stops at a compile error and does not rebuild.

When step 2 stops at a compile error, the wrapper reads the error's place in
the copy, finds the switch above it, leaves that mutant's line out with the
tool's own `// muter:disable-next-line`, and starts again from a fresh clone
and an empty build folder. A verdict only ever comes from a build that
passed from an empty folder. A wrong guess at the mutant at fault costs
mutants, not a wrong verdict.

So the trial's evidence is for the same tool and the same switches, but not
for this path. This file fixes what the wrapper has to show on it.

## What was already seen, by hand, before writing this

Two probes on the trial's fixture package, with the tool run by hand:

- The plan path as it is, with the two mutants that do not compile: exit
  status 3, a results file holding one `stopped` line, one compiler error
  (for `<=`; the `!=` mutant on the same line was not reported), and no
  second build.
- With `// muter:disable-next-line` above that line: 13 mutants planned and
  13 results: 7 failed or crashed with `activated: true`, 3 passed with
  `activated: true`, 2 passed with `activated: false`, 1 timed out.

So the fixture's totals below are not a blind prediction. The two
swift-collections results are: the wrapper's path has not been run on them.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed.

**A1. The fixture** (`experiments/phase1-step2/fixture.py`, 17 mutants
listed). The wrapper has to report, matching each mutant by its source line
and the text before and after:

| Source line | Change | Verdict |
|---|---|---|
| `a.value < b.value` | `<` to `<=` | survived |
| `a.value < b.value` | `<` to `!=` | killed |
| `a.value < b.value` | whole comparison to `false` | killed |
| `a < b ? a : b` | all four mutants | not determinable |
| `while i < n {` | `<` to `<=` | killed |
| `while i < n {` | `<` to `!=` | survived |
| `while i < n {` | `i < n` to `false` | killed |
| `i = i + 1` | `+` to `-` | not determinable (timed out) |
| `return i` | `i` to `0` | killed |
| `x + 1` | both mutants | not reached |
| `a + b` | to `0` | killed |
| `n - 1` | `-` to `+` | killed |
| `n - 1` | to `0` | survived |

Totals: 7 killed, 3 survived, 2 not reached, 5 not determinable, of 17. The
four on `a < b ? a : b` are there because two of them do not compile and the
other two share their line. At least one of the four has to carry the
compiler's error as its reason; the rest say they were left out with their
line. The wrapper has to record two attempts, the first ending in a failed
build, and take no verdict from the first.

**A2. swift-collections #888** (base `187c38b16`, merge commit `172e2d0ef`,
tests filtered to `ContainersTests`, the three package traits). 4 mutants,
all killed, each matching a mutant of run G in
`experiments/phase1-step2/runs.json` by path, line, column, operator and
the text before and after. That includes the mutant in the
`@_alwaysEmitIntoClient` body that went stale in step 1. One attempt.

**A3. swift-collections #885** (base `aaba16c8c`, merge commit `02363b16b`,
tests filtered to `BitCollectionsTests`, the same traits). 27 mutants: 15
killed and 12 survived, each one the same as in run E of `runs.json`, matched
the same way. One attempt.

**A4. Lines.** For #885 the wrapper counts 34 added or changed lines in
Swift source files (12 and 22, by `git diff --numstat`), does not count the
15 lines of the changed test file or the CMake line, and reports mutants on
10 of the 34. For #888 it counts 2 changed source lines.

**A5. The baseline check.** In A1 to A3 the wrapper's own run of the
unchanged tests and the tool's baseline hold the same tests, all passing:
5 for the fixture, 58 for #888, 129 for #885.

**A6. It refuses when it should.** Each of these has to end with no mutant
judged, and say why:

- the project's tests fail at the commit under test;
- the instrumented build fails and no mutant can be blamed;
- the tool's baseline holds different tests from the wrapper's own run.

And each of these has to turn one mutant into "not determinable", shown by
a test of the wrapper on recorded input:

- a `passed` result whose log does not hold the baseline's test counts;
- a `failed` result with `activated: false`;
- a `passed` result with `activated: false` in a run where no mutant was
  recorded as having run;
- a planned mutant with no result, or with two.

**A7. Nothing private in the output.** The wrapper's JSON holds no host
name and no absolute path.

## What decides

All of A1 to A7 pass: the wrapper is the engine's mutation half, and Phase 2
(the receipt) can start from its output.

A2 or A3 differs from the trial in a verdict: stop. One of the two paths is
wrong about a mutant, and that has to be settled by a hand check from a
clean build before anything else.

Anything else fails: fix the wrapper and run again, and say in the report
what failed first.

## Not covered

Xcode projects, Linux, more than one worker, release builds, projects in a
subfolder of their repository, submodules, and `swift test --parallel`. The
wrapper refuses or documents each; none is tested here.
