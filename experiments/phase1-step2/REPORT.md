# Phase 1, step 2: SwiftMutator on swift-collections

Run on 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64, four build
jobs, one mutant at a time. Tool: `Joseph-Cursio/SwiftMutator`, built in
release mode from a clone checked out at `29ed9407`. The checks and the
decision rule were fixed in `PROTOCOL.md` before the tool was run.

## Result

**Four of the five deciding checks pass. M4 fails as it was written, under
the tool's default settings. One flag that was tried removes that failure,
and for that case the protocol's rule says: wrap SwiftMutator, with the
flag.**

| Check | Result | Evidence |
|---|---|---|
| M1. A mutant in the body that went stale | pass | A mutant in `_spanwiseZip` that a hand check catches is reported killed with `activated: true`, from no build folder (run G) and with a build folder present (run H) |
| M2. Nothing is lost | pass | 4 of 4 and 27 of 27 listed mutants have exactly one result in each of the 10 runs, coverage step on or off |
| M3. Traits reach every invocation | pass | The tool's baseline and its completed mutant runs execute 58 tests (#888) and 129 (#885), as the hand runs with traits do. Without traits the #888 filter runs 0 |
| M4. Outcomes are told apart in the results file | **fail** with default settings; pass with `--no-stop-at-first-failure` | By default 6 of 42 killed mutants whose log was kept are labelled "a test failed" though a test process died. With the flag the label fits the log for 23 of 23 |
| M5. Verdicts hold up by hand | pass | 5 of 5 hand checks agree with the tool |

The rule for this case reads: "M2, M3 or M4 fails or is unknown, and M1 and
M5 pass: wrap only if a flag or configuration that was tried here removes
the failure." So the wrapper runs the tool with `--no-stop-at-first-failure`.
That flag has a price, given under "Time".

The first version of this report called all five a pass. A review showed that
was wrong for M4 and unsupported for M1. See "Corrections after review".

What this covers is narrow: one package, two merged PRs, 31 different
mutants, debug builds, one worker, and a 15-mutant package made for the
cases the PRs did not show. See "Limits".

## What was run

Each run is `swift-mutator run --since <base> --changed-lines --workers 1`
on the PR's merge commit, with a configuration that passes the three package
traits, `-j 4` and a test filter. `runs.json` holds every mutant of every
run.

| Run | PR | Project's build folder before | Coverage step | Stops at first failed test | Mutants | Killed | Survived | Wall time |
|---|---|---|---|---|---|---|---|---|
| A | #888 | none (by hand) | off | yes | 4 | 4 | 0 | 45.0 s |
| B | #888 | present (by hand) | off | yes | 4 | 4 | 0 | 42.2 s |
| C | #888 | present (by hand) | off | no | 4 | 4 | 0 | 46.4 s |
| D | #888 | none (by hand) | on | yes | 4 | 4 | 0 | 81.6 s |
| E | #885 | none (by hand) | off | yes | 27 | 15 | 12 | 321.3 s |
| F | #885 | none (by hand) | on | yes | 27 | 15 | 12 | 364.2 s |
| G | #888 | none, recorded | off | yes | 4 | 4 | 0 | 44.8 s |
| H | #888 | present, recorded: 9,126 files, 738 object files | off | yes | 4 | 4 | 0 | 41.4 s |
| I | #888 | none, recorded | off | no | 4 | 4 | 0 | 44.7 s |
| J | #885 | none, recorded | off | no | 27 | 15 | 12 | 420.4 s |

Runs A to F were started from the shell, and nothing recorded what the
project's build folder held. Runs G to J were started by `trial.py tool`,
which cleans the project, optionally builds it, and records the build folder
before the run and the tool's copy after it. Runs D to J keep every mutant's
log. G differs from H only in the starting state, and from I only in the
stop flag.

All 109 result lines have `activated: true`. 0 of 109 are not activated,
timed out or a build error. The test filter was `ContainersTests` for #888
and `BitCollectionsTests` for #885, the targets their test files belong to.

Candidates for the timing run were taken in the order of the Phase 0 sample:
#888 has 4 mutants on its changed lines, #887 has 14, #886 has 0, #885 has
27. #885 is the first with between 20 and 40.

## M1: a mutant in the body that went stale

The change of #888 is two lines in `_spanwiseZip`, an
`@_alwaysEmitIntoClient` function. Step 1 showed that after an edit to this
body a rebuild can leave the tests passing. The tool makes four mutants on
those lines. The first in file order, `ca - a.count` to `ca + a.count`, was
applied by hand and built from no build folder: 2 of 58 tests fail, the two
Phase 0 witnesses. This is a different change from the one step 1 used,
which put the original bug back.

The tool reports that mutant killed with `activated: true` in run G (no
build folder) and in run H (a build folder built from the unmutated commit
just before). The other three mutants are killed in both runs too.

In run H the tool copied the project with its build folder, and afterwards
0 of the 738 object files in its copy were identical to the project's. So
nothing shows the copied build being reused, and this starting state did not
put the tool in the situation step 1 found dangerous. The check passes as
written. It is weaker evidence than it was meant to be.

## M3: traits

A hand run of the #888 filter executes 58 tests with the traits and 0
without. The tool's baseline executes 58 in every #888 run, and so do the
mutant runs that reach the end of the bundle (4 of 4 that did, in runs C and
I). For #885 the hand baseline, the tool's baseline and all 36 surviving
mutant runs execute 129, and so do the 15 killed mutants of run J.

Traits are passed as test arguments in the configuration file. The tool has
no setting of its own for them, and needed none.

## M4: what the results file says

The protocol asked whether, from the results file alone, each mutant falls
in exactly one of six classes, two of them "killed by a failed test" and
"killed by a crash".

**With default settings it does not.** The tool stops a mutant's run at the
first failed test and labels it `failed`. For 6 of the 42 killed mutants
whose log was kept under default settings (the two `-` to `+` mutants of
#888, in runs D, G and H), the log shows a failed assertion and then a test
process ended by a signal. The file says "a test failed" for a mutant that
also crashes the tests.

**With `--no-stop-at-first-failure` it did, on what was seen.** In runs C, I
and J the label fits the log for 23 of 23 killed mutants: 4 labelled
`runtimeError`, each with a process ended by a signal, and 19 labelled
`failed`, each with failed assertions, no signal and a full count of
executed tests. Runs G and I differ in this flag alone.

Result lines by the tool's label, over all ten runs:

| Label in the file | Lines, of 109 |
|---|---|
| `failed`, activated | 69 |
| `runtimeError`, activated | 4 |
| `passed`, activated (survived) | 36 |
| `passed`, not activated | 0 |
| `timeout` | 0 |
| `buildError` | 0 |

The last three were not produced by swift-collections. They were produced
on purpose afterwards; see "The outcomes swift-collections did not show".

Whether a mutant was killed or survived was the same in every run that
tested it, with either setting: 4 of 4 for #888 across seven runs, 27 of 27
for #885 across three.

## M5: hand checks

Each hand check applies one mutation to a clean checkout, builds from no
build folder, runs the same tests and is held to step 1's completeness rule,
plus a recorded exit status and no skipped test (`hand-checks.jsonl`,
`hand-baselines.json`). Each record names the tool's mutant it stands for.

| Mutant | Tool | By hand |
|---|---|---|
| #888, `Container+SpanwiseZip.swift:61`, `-` to `+` | killed | caught: 2 of 58 fail |
| #885, `BitSet.Counted.swift:925`, `self.count == c` to `true` | survived | not caught: 0 of 129 fail |
| #885, `BitSet.Counted.swift:925`, `self.count == c` to `false` | killed | caught: 2 of 129 fail |
| #885, `BitSet.Counted.swift:925`, `false` to `true` | killed | caught: 2 of 129 fail |
| #885, `BitSet.Counted.swift:1004`, `self.count <= c` to `true` | survived | not caught: 0 of 129 fail |

The four #885 mutants are the first two killed and the first two survived
in the order the protocol fixed. The checks were run twice, the second time
with the stricter helper, with the same verdicts.

## The outcomes swift-collections did not show

Added after review, and not part of the protocol. `fixture.py` makes a
package of one library and two test targets, one XCTest and one Swift
Testing, whose 15 mutants have to come out a known way: the expectation for
each was written from the source and committed before the tool tested the
package (`fixture-run.json`).

| What the source dictates | Mutants | The tool |
|---|---|---|
| Killed by an XCTest test | 7 | 7 killed |
| Killed, and only a Swift Testing test can do it | 1 | 1 killed |
| Survives: no test tells the difference | 2 | 2 survived, activated |
| Its code is in a function no test calls | 2 | 2 `passed` with `activated: false` |
| The loop never ends | 1 | 1 `timeout`, after the 20-second limit |
| Does not compile: the type has `<` and no other comparison | 2 | 2 `buildError` |

15 of 15 agree. What this adds:

- **A mutant whose code does not run is marked.** It comes back `passed`
  with `activated: false`, as documented. Counted as it is labelled, it
  would be a survivor.
- **A shared build that fails is rebuilt on top.** The tool built, failed,
  took one mutant out, built again in the same copy, failed, took the second
  out, and built a third time. `PLAN.md`'s rule 4 says never to build on top
  of an instrumented build folder. Here the 13 mutants that were left all
  came out right, two of them in the `@_alwaysEmitIntoClient` function that
  held both mutants that do not compile. That is one small package. It does
  not show the practice is safe.
- **`buildError` is one bucket.** The tool writes the same `outcome` and
  `endedBy` for a mutant taken out because it does not compile and, by its
  documentation, for one whose test command could not start. The mutant's
  log says which. The file alone does not.
- **Swift Testing tests are run and can kill.** One test, one mutant.

The fixture runs without a test filter, which the tool handles differently
from the filtered runs on swift-collections.

## Time

Run E, 27 mutants on the changed lines of #885, default settings, 321.3
seconds in all:

| Part | Time |
|---|---|
| The tool's one build and baseline test run | 41.7 s, of which the build 23.9 s |
| 15 killed mutants | 6.5 to 6.8 s each, mean 6.6 |
| 12 surviving mutants | 13.3 to 13.8 s each, mean 13.6 |
| All 27 mutants | 262.5 s, 9.7 s per mutant |
| Not in the lines above | 17.1 s |

A killed mutant stops at its first failed test, and a survivor runs every
test, so in this run a survivor cost twice as much.

**The flag the rule requires removes that saving.** Run J is run E with
`--no-stop-at-first-failure`: every mutant takes 13.2 to 13.7 seconds, the
27 take 362.5, and the run 420.4, which is 99.1 seconds or 31% more. In
return every killed mutant lists all the tests that fail for it.

For scale, step 1's arithmetic for rebuilding from a clean build folder per
mutant is 30 × 23.0 s = 690 s of build for 30 mutants, or 621 s for these
27, before any test runs.

Runs D and F, with the coverage step, took 36.6 and 42.9 seconds longer than
runs A and E and gave the same results. D also keeps every log and A does
not, so the first difference is not the coverage step's cost alone.

Listing the mutants without testing them took 2.2 seconds, timed once, on
#888.

## What a wrapper has to know

Observed in these runs:

- **Mutants cover part of a change.** #885 adds or changes 34 source lines.
  The 27 mutants sit on 10 of them. The other 24 get no mutant, which says
  nothing about their tests. A receipt has to count changed lines, not only
  mutants.
- **The list of killing tests is cut short by default.** With stopping at
  the first failure, the line-61 ternary mutant names two failed tests in
  run G and one in run H.
- **A test filter changes how mutants are run.** The tool says that with a
  filter in the test arguments it runs each mutant through `swift test`,
  which it estimates at about a second more per mutant.
- **It writes beside and inside the project.** `run` leaves
  `<project>_mutated.noindex` (586 MB after the last run),
  `<project>_muter_logs` (4.6 MB for ten runs) and a lock file beside the
  project. `mutate-without-running` writes `muter-mappings.json` into the
  project folder itself and a `<project>_plan.noindex` (34 MB) beside it. A
  wrapper should give it a scratch copy.
- **The results file is not fit to publish as it is.** Its header names the
  machine and holds absolute paths. `runs.json` here is a reduction.
- **A mutant's column is not always where its text starts.** On line 925 the
  comparison starts at column 33; "replaced with true" is reported at 33 and
  "replaced with false" at 48. Lines are right in every case seen.
- **The tool's identifier does not hold the replacement.** It is made from
  the file, operator, line, column and offset, such as
  `Container+SpanwiseZip_d500e3cde9660cf1_ChangeArithmeticOperator_61_56_2374`,
  and the documentation says repeats of one place and operator share one.
  The reduction here matches listed mutants to results by place, operator
  and the text before and after.
- **Mutants the coverage step leaves out are in the header.** The results
  file's header has a `mutantsNotCovered` list. It was empty in both runs
  with coverage on, so what a filled one looks like was not seen. The tool's
  README says such mutants are in no report or count.

## The survivors in #885

12 of the 27 mutants on the lines that #885 changed survive, in all three
runs, and two of them were confirmed by hand. That is the kind of finding
the tool is for, on a fix that was reviewed and merged.

It is not yet a statement about the tests. The two confirmed survivors
replace a comparison of counts in a `guard … else { return false }`. If that
guard only saves work and never changes the answer, no test could tell the
mutant from the original. Whether it does was not examined. A receipt will
need a way to say "survived" without implying "the tests are missing
something".

## Limits

- One package, two PRs, 31 different mutants, five hand checks.
- Both swift-collections test targets are XCTest. Swift Testing was seen
  only in the fixture, with one test.
- One worker, debug builds, SwiftPM only, macOS only.
- The tool has no release. This is one commit of a tool that changes often.
  The binary was built from a clone checked out at the stated commit;
  nothing recorded ties the binary's hash to that commit.
- No run reused a build folder, so M1 says nothing about what the tool does
  when it can.
- A shared build that fails was seen once, in a 15-mutant package.
- A filled `mutantsNotCovered`, a mutant taken out with others, a test
  command that cannot start, more than one worker, resuming and reusing
  runs: not seen.
- For runs A to F the starting state is as set up by hand, with no record.
- Run C differs from run B in two flags. Runs G and I are the pair that
  differs in one.

## Decision and next step

Wrap SwiftMutator, on these terms. The first is what the protocol's rule
requires. The rest come from `PLAN.md`'s rules and from what the trial saw.

1. Run the tool with `--no-stop-at-first-failure`. Without it the wrapper
   could still say killed or survived, which never differed between
   settings, but it could not say how a mutant was killed, and the protocol
   asked for that.
2. List the mutants first (`mutate-without-running --skip-coverage`) and
   match them to results by place, operator and text. A listed mutant with
   no result, or with more than one, is "not determinable".
3. Count changed lines as well. A changed line with no mutant is reported
   as such, apart from lines whose mutants were killed.
4. Run with `--skip-coverage` on a scratch copy that has no build folder.
5. Killed needs `activated: true`. Survived needs `passed`, `activated:
   true`, a run that exited by itself with status 0, and the full count of
   tests. `passed` with `activated: false` is "not reached", on the
   conditions of rule 2. Timeouts, build errors and anything else are "not
   determinable", with the reason from the log.
6. If the tool reports any failed build, its run was built on top of an
   instrumented build. Killed mutants stand. Survivors and not-reached
   mutants of that run are "not determinable" until a run with no failed
   build confirms them. How to get such a run, with the mutants that do not
   compile left out, is for step 3 to work out.
7. Check the tool's baseline against a run of the wrapper's own: the same
   tests, all passing.
8. Pin the tool's commit and record it, with the binary's hash, in the
   receipt.

## Corrections after review

The first version of this report said all five checks pass. A review found:

- **M4 did not pass as written.** The first version listed "how a mutant
  was killed is not stable" as something a wrapper should know, and still
  counted M4 as a pass. The protocol asked for exactly that distinction, so
  it was a failure. Run D already held the evidence: two mutants labelled
  `failed` whose logs show a process ended by a signal. Runs G, I and J were
  added to find out what the stop flag changes, and the decision now goes
  through the rule's third branch and not its first.
- **M1's second starting state had no record.** Run B's project did hold a
  build folder, but nothing kept shows it, and the sentence that the tool's
  copy "was built in full" was an inference from build times. Runs G and H
  repeat the pair with the state recorded and the object files compared.
  M1 now rests on those two.
- **The plan called the M1 mutant "the mutant that went stale".** It is a
  different change in the same body. Corrected here and in `PLAN.md`.
- **A shared build that fails had not been looked at**, though `PLAN.md`
  said the trial must establish what the tool then reports, and the tool's
  documented recovery conflicts with rule 4. The fixture was added, and term
  6 above.
- **The wrapper's terms had gaps**: no count of changed lines, matching by
  the tool's identifier, and "survived" without asking for a complete run.
  Terms 2, 3 and 5.
- **The helper** could have recorded a hand check as caught or not caught
  with a skipped test or no exit status. It now cannot, the five checks were
  run again, and each names its mutant. Its classes for the results file now
  say "labelled" where the label is the tool's, and name what they cannot
  classify. The reduction checks that a results file is one whole session,
  matches by content, and keeps the exit status, the killing tests and what
  each kept log shows.
- **Numbers**: survivors average 13.6 seconds, not 13.5. 17.1 seconds of run
  E are outside the listed parts. The coverage differences are between runs
  that also differ in log keeping. The statement that `ContainersTests` is
  only compiled with a trait was more than the evidence: the filter runs 58
  tests with traits and 0 without. The statement that mutants left out by
  coverage appear in no report came from the README; the results header has
  a list for them.

One error was made while correcting. The helper first read the tool's
`endedBy: couldNotRun` as "the test command could not start". The tool
writes that value for mutants that do not compile too, so the first fixture
run showed 13 of 15 agreeing, with both mutants that do not compile put in
the wrong class by the helper. The helper was changed to the tool's one
bucket and the fixture rerun: 15 of 15. The expectations were not changed.

## Reproducing

```sh
git clone https://github.com/Joseph-Cursio/SwiftMutator.git .work/tools/SwiftMutator
(cd .work/tools/SwiftMutator && git checkout 29ed9407 && swift build -c release -j 4 --product swift-mutator)
git clone .work/repos/swift-collections .work/trial/swift-collections
mkdir -p .work/trial/conf     # one configuration file per PR, as below

cd experiments/phase1-step2
SM=../../.work/tools/SwiftMutator/.build/out/Products/Release/swift-mutator

# The lists of mutants, from .work/trial/swift-collections at each merge commit.
# Each writes muter-mappings.json there; move it to .work/trial/plan-<PR>.json.
$SM mutate-without-running --since <base> --changed-lines --skip-coverage --skip-update-check -c <config>

python3 trial.py tool --name G --pr 888 -- --skip-coverage --keep-all-logs
python3 trial.py tool --name H --pr 888 --warm -- --skip-coverage --keep-all-logs
python3 trial.py tool --name I --pr 888 -- --skip-coverage --keep-all-logs --no-stop-at-first-failure
python3 trial.py tool --name J --pr 885 -- --skip-coverage --keep-all-logs --no-stop-at-first-failure

python3 trial.py baseline --commit 172e2d0ef --targets ContainersTests
python3 trial.py baseline --commit 172e2d0ef --targets ContainersTests --no-traits
python3 trial.py baseline --commit 02363b16b --targets BitCollectionsTests
python3 trial.py hand --commit <merge commit> --targets <test target> --file <path> \
    --line <n> --column <n> --before=<text> --after=<text> --tool-id <the tool's id>

python3 trial.py collect      # also reads runs A to F, which were started by hand
python3 fixture.py
```

The configuration file for #888. For #885 the filter names
`BitCollectionsTests`.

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
- `runs.json`: the ten runs, reduced from the tool's results files and logs.
- `hand-baselines.json`, `hand-checks.jsonl`: the unmutated runs and the five
  hand checks.
- `fixture.py`, `fixture-run.json`: the package made for the missing
  outcomes, its expectations and the result.
- `trial.py`: the runner, the hand-check helper and the reduction.
