# Phase 1, step 2: SwiftMutator on swift-collections

Run on 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64, four build
jobs, one mutant at a time. Tool: `Joseph-Cursio/SwiftMutator`, built in
release mode from a clone checked out at `29ed9407`. The checks and the
decision rule were fixed in `PROTOCOL.md` before the tool was run.

## Result

**M1, M2, M3 and M5 pass. M4 fails, and no flag that was tried removes the
failure. By the rule as it was written, the answer is: do not wrap
SwiftMutator.**

**This report also says that M4 was the wrong check, and left the decision
to the owner.** The reasons are under "Decision". **The owner decided on
2026-12-09 to amend M4 and wrap the tool.** That sets the rule aside after
the result was known, so both answers stay in this report: what the rule
says, and what was done.

| Check | Result | Evidence |
|---|---|---|
| M1. A mutant in the body that went stale | pass | A mutant in `_spanwiseZip` that a hand check catches is reported killed with `activated: true`, from no build folder (run G) and with a build folder present (run H) |
| M2. Nothing is lost | pass | 4 of 4 and 27 of 27 listed mutants have exactly one result in each of the 10 runs, coverage step on or off |
| M3. Traits reach every invocation | pass | The tool's baseline and its completed mutant runs execute 58 tests (#888) and 129 (#885), as the hand runs with traits do. Without traits the #888 filter runs 0 |
| M4. Outcomes are told apart in the results file | **fail** | The file cannot tell "killed by a failed test" from "killed by a crash", with the default settings or with `--no-stop-at-first-failure`. Three mutants do both, and their label changes with the setting, in opposite directions |
| M5. Verdicts hold up by hand | pass | 5 of 5 hand checks agree with the tool |

What did not vary, in 10 runs on the PRs and 2 on a package made for the
purpose: whether a mutant was killed, survived, did not run, timed out or
did not compile.

The first version of this report called all five a pass, and the second
called M4 a pass with a flag. Two reviews and one more experiment showed
both were wrong. See "Corrections after review".

What this covers is narrow: one package, two merged PRs, 31 different
mutants, debug builds, one worker, and a 17-mutant package made for the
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

In run H the tool copied the project with its build folder. Afterwards, 0
of the 738 object files in its copy had the contents of the file at the same
path in the project. So every object file was written again. Whether the
build used anything else from the copied folder was not measured. The check
passes as written: it asks about the project's starting state. It is weaker
evidence than it was meant to be, because this starting state may not have
put the tool in the situation step 1 found dangerous.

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

It does not, and it cannot. Three mutants in this trial both fail an
assertion and end a test process with a signal: the two `-` to `+` mutants
of #888, and one in the fixture package that was written to do so. The tool
gives each one label, and which one depends on the setting and on the order
the tests run in:

| Mutant | Default: stop at the first failed test | `--no-stop-at-first-failure` |
|---|---|---|
| #888, line 61, `-` to `+` | `failed` (runs A, B, D, G, H) | `runtimeError` (runs C, I) |
| #888, line 62, `-` to `+` | `failed` | `runtimeError` |
| fixture, `pick`, `-` to `+` | `runtimeError` | `failed` |

In #888 the assertion fails first and the crash comes later in the same
bundle. In the fixture the crash is in the bundle that runs first and the
failed assertion in another. So neither setting makes the label a property
of the mutant.

On the PR runs alone, the flag looked like a fix. By default 6 of the 42
killed mutants whose log was kept are labelled `failed` though a process
died. With the flag the label fitted the log for 23 of 23. The fixture's one
mutant is the counterexample, and the tool's source agrees with it: on a
completed run it looks for a failed-test summary before it looks at how the
process ended.

A second distinction is missing from the file. A mutant taken out of the
build because it does not compile and, by the tool's documentation, one
whose test command could not start are both written as `buildError` with
`endedBy: couldNotRun`. The mutant's log says which.

Result lines by the tool's label, over the ten PR runs:

| Label in the file | Lines, of 109 |
|---|---|
| `failed`, activated | 69 |
| `runtimeError`, activated | 4 |
| `passed`, activated, exited with status 0 | 36 |
| `passed`, not activated | 0 |
| `timeout` | 0 |
| `buildError` | 0 |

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
package of one library and three test targets, two XCTest and one Swift
Testing, whose 17 mutants have to come out a known way. The expectation for
each was written from the source and committed before the tool tested the
package. An expectation is a class and a witness in the mutant's log, and
both have to be there. The package was tested with default settings and with
`--no-stop-at-first-failure` (`fixture-run.json`).

| What the source dictates | Mutants | The tool, both settings |
|---|---|---|
| Killed by an XCTest assertion | 7 | 7 killed, each log with the failed assertion and no crash |
| Killed, and only a Swift Testing test can do it | 1 | 1 killed, its log with the recorded issue |
| Fails an assertion in one bundle and crashes another | 1 | 1 killed; labelled a crash by default and a failed test with the flag |
| Survives: no test tells the difference | 3 | 3 `passed`, activated, exited with status 0 |
| Its code is in a function no test calls | 2 | 2 `passed` with `activated: false` |
| The loop does not end within the time limit | 1 | 1 `timeout`, after the 20-second limit |
| Does not compile: the type has `<` and no other comparison | 2 | 2 `buildError`, each log saying it does not compile |

17 of 17 agree in each run. What this adds:

- **A mutant whose code does not run is marked.** It comes back `passed`
  with `activated: false`, as documented. Counted as it is labelled, it
  would be a survivor.
- **A shared build that fails is rebuilt on top.** In each run the tool
  built, failed, took one mutant out, built again in the same copy, failed,
  took the second out, and built a third time. `PLAN.md`'s rule 4 says never
  to build on top of an instrumented build folder. Here the 15 mutants that
  were left all came out right, two of them in the `@_alwaysEmitIntoClient`
  function that held both mutants that do not compile. That is one small
  package. It does not show the practice is safe. The tool's source has a
  second kind of retry, which rewrites switches without taking a mutant
  out; it was not seen.
- **Swift Testing tests are run and can kill.** One test, one mutant.

The fixture runs without a test filter, which the tool handles differently
from the filtered runs on swift-collections. The timeout mutant's loop would
trap on overflow in the end; it is far past the time limit by then.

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

**Not stopping at the first failure removes that saving.** Run J is run E
with `--no-stop-at-first-failure`: every mutant takes 13.2 to 13.7 seconds
(mean 13.4), the 27 take 362.5, and the run 420.4, which is 99.1 seconds or
31% more. Its baseline took 41.4 seconds. In return every killed mutant
lists all the tests that fail for it. E's starting state is as set up by
hand; J's is recorded.

For scale, step 1's arithmetic for rebuilding from a clean build folder per
mutant is 30 × 23.0 s = 690 s of build for 30 mutants, or 621 s for these
27, before any test runs.

Runs D and F, with the coverage step, took 36.6 and 42.9 seconds longer than
runs A and E and gave the same outcome and activation for every mutant. D
also keeps every log and A does not, so the first difference is not the
coverage step's cost alone. E and F differ in the coverage step only.

Listing the mutants without testing them took 2.2 seconds, timed once, on
#888.

## What a wrapper has to know

Observed in these runs:

- **Mutants cover part of a change.** #885 adds or changes 34 lines in two
  Swift source files, by git's count (12 and 22; one more line is in a CMake
  file). The 27 mutants sit on 10 of the 34. The other 24 get no mutant,
  which says nothing about their tests. A receipt has to count changed
  lines, not only mutants, and say which lines it counts.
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
  nothing recorded ties the binary's hash to that commit, and the build
  changed the clone's `Package.resolved`.
- No run is known to have reused a build folder, so M1 says nothing about
  what the tool does when it can. The fixture's retries after a failed build
  did build on top of one, and came out right in that one case.
- A shared build that fails was seen in one 17-mutant package.
- A filled `mutantsNotCovered`, a mutant taken out with others, a test
  command that cannot start, more than one worker, resuming and reusing
  runs: not seen.
- For runs A to F the starting state is as set up by hand, with no record.
- Run C differs from run B in two flags. Runs G and I are the pair that
  differs in one.

## Decision

**By the rule as written: do not wrap.** M1 and M5 pass and M4 fails. The
rule for that case is "wrap only if a flag or configuration that was tried
here removes the failure", and none does.

**M4 was the wrong check.** `CLAUDE.md` says that when a rule turns out to
be wrong, the report says so and does not quietly change it. So:

- M4 asked for each mutant to fall in exactly one of six classes. Two of
  them, "killed by a failed test" and "killed by a crash", are not exclusive.
  A mutant can do both, and 3 of the 48 different mutants seen here do.
  Which one a run shows depends on the order of the tests and on where the
  run stops. No results file could pass the check as written.
- The classes the engine needs were fixed before this trial, in `PLAN.md`'s
  rule 2: killed, survived, not reached by any test, not determinable. How a
  mutant was killed is not among them.
- On those four classes the tool was right every time it could be checked:
  5 of 5 hand checks, 17 of 17 fixture expectations in each of two runs, and
  the same killed-or-survived answer for all 31 PR mutants in every run and
  setting.

**The choice is the owner's**, because it sets aside a rule that was fixed
in advance:

- *Apply the rule.* Write the small mutator `PLAN.md` describes. It would
  have to solve what this tool already solves: a switch that compiles in
  inlinable bodies, activation records, changed-line selection, and mutants
  that do not compile.
- *Amend M4 to the four classes and wrap.* This is what the author
  recommends. The evidence against the tool is about a label the engine
  would not publish. The evidence for it is on the question the project
  exists for.

**The owner's decision, 2026-12-09: amend M4 to the four classes and wrap
SwiftMutator.** It was made with this report as it stands above, after the
result was known. `PROTOCOL.md` is not edited. Anyone weighing the trial
should read it as: four of five checks passed as written, the fifth failed
as written, and the owner judged the fifth to have asked the wrong question.

The terms of the wrapper, from `PLAN.md`'s rules and from what the trial
saw:

1. Never report how a mutant was killed. The tool's `failed` and
   `runtimeError` are read as one class.
2. List the mutants first (`mutate-without-running --skip-coverage`) and
   match them to results by place, operator and text. A listed mutant with
   no result, or with more than one, is "not determinable".
3. Count changed lines as well. A changed line with no mutant is reported
   as such, apart from lines whose mutants were killed.
4. Run with `--skip-coverage` on a scratch copy that has no build folder.
   What the tool writes for a mutant its coverage step leaves out was never
   seen, so that step stays off.
5. Killed needs `activated: true`. Survived needs `passed`, `activated:
   true`, a run that exited by itself with status 0, and the baseline's
   tests, each one passing. The tool's kept logs give a count of tests and
   not their names, so how the wrapper gets each test's outcome is open.
   `passed` with `activated: false` is "not reached", on the conditions of
   rule 2. Timeouts, build errors and anything else are "not determinable",
   with the reason from the log.
6. If the tool built again after a failed build, which shows in its log
   folder and not only in its result lines, that run gives no verdicts. All
   its mutants are "not determinable" until a run with no failed build. How
   to get such a run, with the mutants that do not compile left out, is the
   first thing step 3 has to work out.
7. Check the tool's baseline against a run of the wrapper's own: the same
   tests, all passing.
8. Pin the tool's commit and record it, with the binary's hash, in the
   receipt.

`--no-stop-at-first-failure` is then a choice, not a requirement: it costs
31% more time on #885 and gives the full list of tests that catch each
mutant.

## Corrections after review

This report was reviewed twice, and each review changed its result.

**The first version said all five checks pass.** The first review found:

- **M4 did not pass as written.** The first version listed "how a mutant
  was killed is not stable" as something a wrapper should know, and still
  counted M4 as a pass. The protocol asked for exactly that distinction.
  Run D already held the evidence: two mutants labelled `failed` whose logs
  show a process ended by a signal.
- **M1's second starting state had no record.** Run B's project did hold a
  build folder, but nothing kept shows it, and the sentence that the tool's
  copy "was built in full" was an inference from build times. Runs G and H
  repeat the pair with the state recorded. M1 now rests on those two.
- **The plan called the M1 mutant "the mutant that went stale".** It is a
  different change in the same body.
- **A shared build that fails had not been looked at**, though `PLAN.md`
  said the trial must establish what the tool then reports. The fixture was
  added.
- **The wrapper's terms had gaps**: no count of changed lines, matching by
  the tool's identifier, "survived" without a complete run.
- **The helper** could have recorded a hand check on incomplete evidence.
  The five checks were run again with a stricter one, and each names its
  mutant.
- **Numbers and statements**: survivors average 13.6 seconds, not 13.5;
  17.1 seconds of run E are outside the listed parts; the A and D runs
  differ in log keeping as well as coverage; `ContainersTests` was said to
  be compiled only with a trait, where the evidence is that the filter runs
  58 tests with traits and 0 without; mutants left out by coverage were
  said, after the README, to be in no report, where the results header has
  a list for them.

**The second version said M4 passes with `--no-stop-at-first-failure`, so
the rule gives "wrap, with the flag".** Runs G, I and J supported that: 23 of
23. The second review pointed out that the tool's source can still label a
crash as a failed test with the flag, that the fixture had only been run
with default settings, and that the report claimed more than the PR runs
show. The fixture was given a mutant that does both, in two bundles, and
was run with both settings. The label flipped the other way. So M4 fails
with either setting, and the result above is the third.

The second review also found, and this version changes:

- "Killed mutants stand" after a failed build was an exception to rule 4
  that nothing supports. Term 6 now gives no verdicts from such a run.
- The fixture's tally could agree for the wrong cause. Each expectation now
  needs its witness in the log, and a run that is not one whole session
  gets no tally.
- The hand helper compared the number of skipped tests, not which. It now
  takes no skips at all, in the baseline or the check, and requires the
  tool's mutant to be named. The five committed checks have none.
- The helper's classes called a `passed` line a survivor without looking at
  how the run ended, and called a `failed` line without activation a kill.
  Both are now named as what they are. No committed line is affected: all
  36 survivors exited with status 0 and all 109 lines are activated.
- Run H's object files show that every object file was written again, not
  that nothing of the copied build was used.
- The steps under "Reproducing" did not work as written.

One point of the second review was checked and not taken: it counted 33
changed Swift lines in #885. git counts 34 in the two Swift files, and one
more in a CMake file. The report now says which lines it counts.

**Three errors were made in the helpers while correcting**, each caught
because the expectations were committed before the run:

- The helper read the tool's `endedBy: couldNotRun` as "the test command
  could not start". The tool writes it for mutants that do not compile too.
  The first fixture run showed 13 of 15, with both such mutants in the wrong
  class. The class was renamed to the tool's one bucket.
- That rename let any build error satisfy "does not compile". The witness
  in the log is now required as well.
- The pattern for a failed XCTest assertion was written with a doubled
  backslash and matched nothing, so the first run with witnesses showed 10
  of 17: every XCTest kill lacked its witness. The pattern was corrected
  and the package tested again: 17 of 17 in both settings.

The expected classes and the package's source were not changed in any of
these. The second review compared them between commits.

## Reproducing

From the repository root:

```sh
git clone https://github.com/Joseph-Cursio/SwiftMutator.git .work/tools/SwiftMutator
(cd .work/tools/SwiftMutator && git checkout 29ed9407 && swift build -c release -j 4 --product swift-mutator)
git clone .work/repos/swift-collections .work/trial/swift-collections
mkdir -p .work/trial/conf     # 888.yml and 885.yml, as below
SM="$PWD/.work/tools/SwiftMutator/.build/out/Products/Release/swift-mutator"

# The lists of mutants. For #888: base 187c38b16, merge commit 172e2d0ef.
# For #885: base aaba16c8c, merge commit 02363b16b.
(cd .work/trial/swift-collections && git checkout --detach 172e2d0ef &&
  "$SM" mutate-without-running --since 187c38b16 --changed-lines --skip-coverage --skip-update-check \
    -c "$OLDPWD/.work/trial/conf/888.yml" && mv muter-mappings.json ../plan-888.json)

cd experiments/phase1-step2
python3 trial.py tool --name G --pr 888 -- --skip-coverage --keep-all-logs
python3 trial.py tool --name H --pr 888 --warm -- --skip-coverage --keep-all-logs
python3 trial.py tool --name I --pr 888 -- --skip-coverage --keep-all-logs --no-stop-at-first-failure
python3 trial.py tool --name J --pr 885 -- --skip-coverage --keep-all-logs --no-stop-at-first-failure

python3 trial.py baseline --commit 172e2d0ef --targets ContainersTests
python3 trial.py baseline --commit 172e2d0ef --targets ContainersTests --no-traits
python3 trial.py baseline --commit 02363b16b --targets BitCollectionsTests
python3 trial.py hand --commit <merge commit> --targets <test target> --file <path> \
    --line <n> --column <n> --before=<text> --after=<text> --tool-id <the tool's id>

python3 fixture.py
python3 trial.py collect
```

Runs A to F were started by hand from the shell, with the flags `runs.json`
lists for each, in the trial clone at the PR's merge commit. `collect` reads
their log folders by the names in `trial.py`, so on another machine those
six entries have to be removed from `RUNS` or run again and renamed.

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
  outcomes, its expectations and the two runs.
- `trial.py`: the runner, the hand-check helper and the reduction.
