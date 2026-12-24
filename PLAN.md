# swift-telltale: plan

**Status (2026-12-24):** Phase 0 is done and fail-before passed its decision
rule. Phase 1 is done in nine steps: the rebuild rule, a trial of
SwiftMutator, the wrapper, line coverage for the wrapper, fail-before
in the tool, two reworks of how it reads the tests' outcomes, one of how
it knows the tests of a touched test target, and one of which files it
undoes. The trial's rule, as written, said not to
wrap the tool; the owner decided that one of its five checks was wrong,
amended it, and chose to wrap (see "Step 2" under "Phase 1" below). The
wrapper, `telltale mutants`, is the first code of the tool and passed its
acceptance checks (see "Step 3"). With line coverage it tells a survivor a
test ran from one no test got to (see "Step 4"). `telltale fail-before` is
the plan's second check, and gives Phase 0's answer for one pull request of
each kind (see "Step 5"). It reads which tests failed from the report the
test runner writes, not from the console (see "Step 6"). Both checks are in
the tool. Phase 2 has begun:
`telltale receipt` puts the two checks' outputs together (see "Phase 2").
It was reviewed and reworked; nine of its ten expectations pass, and the
tenth, a column in SARIF, stays unmet by the owner's decision. The owner
settled its wording: one heading changes, and a test may be said to pass
(step 2 of Phase 2, done). The rework of step 6 had a second review, and
what it found is dealt with in step 7: the console of both runs is
compared for what XCTest says of each test, so that a test which skips
itself or whose process ends early without the change no longer reads as
"no test notices". Step 7 had a review of its own, which took two of its
additions out again. Three of its eleven expectations fail as written,
each because the expectation was wrong (see "Step 7"). Open beside it:
nothing: the stale build is reported upstream, as swiftlang/swift-build
issue 2063. The rework after step 7's review had two reviews more: one
cut short by the reviewing service, of which what it left behind was
read, and one of ordinary packages only, with eight findings. What they
showed is dealt with (see "After the step was merged" in step 7's
report): above all, a change that undoes a file with test code in it is
not judged, and an XCTest test that XCTest never ran stops "no test
notices". Step 8 stops reading the text of test files: the tests of a
touched test target are asked of `swift test list`, and all ten of its
expectations pass. Two reviews of it made thirteen findings, which are
dealt with in its report but for one that is put to the owner: above all,
the target of an undone file is looked at for test code with every target
it depends on, and the list is of every test whatever test library is
switched off. Step 9 is the owner's answer to the one that was put to
them: a changed file that is no target's, such as a fixture a test reads
from outside its folder, is kept and named, and all ten of its
expectations pass. Both reports for upstream are filed. Phase 3 has
begun: a workflow runs the two checks on a pull request of this
repository and posts the receipt as one comment, which later runs change
(see "Phase 3"). All ten of its expectations pass for the workflow as
it stood after nine runs on GitHub, two of them after a fault was put
right. A review then changed the workflow again, and that ran in step 2.
Step 2 of Phase 3 is done: the setup is in one place, and a workflow
makes its caches on the default branch. One pull request's first run
with them took two and a quarter minutes, where one without took nine.
Five of its six expectations pass. The third fails: the first run that
was to make the caches kept none, and a second one, after a change, did
(`experiments/phase3-step2/REPORT.md`). Step 3 of Phase 3 is done: a change with nothing for the checks to
look at is no longer built, and its receipt says so in a sentence. On
GitHub the two checks took 5 seconds for one such pull request, where
they took 67 for the one before it. Nine of its ten expectations pass. The sixth fails, and was
wrong about what the tool did before
(`experiments/phase3-step3/REPORT.md`). Step 4 of Phase 3 is done:
telltale is kept in the cache, by the contents of what its build reads,
and the run on the default branch that makes the caches makes it too.
One pull request with nothing to check took 44 seconds for its job,
where the last one before it took 79. All eight of its expectations
pass (`experiments/phase3-step4/REPORT.md`). Step 5 of Phase 3 is
done: a check's reason is one code span where its line fits, a backtick
with a combining mark no longer ends a code span early, a telltale from
the cache checked a change with source lines, and a change to
`Sources/` alone started the run that makes the caches. All ten of its
expectations pass (`experiments/phase3-step5/REPORT.md`). Step 6 of
Phase 3 is done: on GitHub, with telltale from the cache, 99.5 % of
what the first pass of the two checks took over a pass after a build
was in `swift package describe`, 7.2 and 4.4 seconds where four later
ones took 0.5. Whether it is paid once in a job, and what a build does,
its rules do not say (`experiments/phase3-step6/REPORT.md`). The
repository was made public on 2026-12-11 (decision 26). Step 7, the
owner's choice, ran the checks on five pull requests of a copy of a
public package, `apple/swift-argument-parser` (decision 27), through a
workflow another repository calls, pinned by commit. The runner gave
this machine's answer for 5 of 5 in both checks. S9 fails: 4 of 10
checks took more than four times as long as here, though the longest
job took 14 minutes 32 seconds of its 45, and one comment is 58 lines. By the
step's rule the next step would be to limit what one job tries; the
owner decided not to follow that rule as written (decision 29). Phase
0's category agrees for 4 of 5 (`experiments/phase3-step7/REPORT.md`),
and the fifth is not a fault of the tool (decision 30). Step 7 is done.
Step 8, the owner's choice, is done: the receipt gives a reason its
changes share once, and leaves out tables that say nothing, so the
comment step 7 found at 58 lines would have 42. Seven of its eight
expectations pass and one is unknown, since the runner it named no
longer runs (`experiments/phase3-step8/REPORT.md`). Step 9 is pull
requests from forks (decision 31): the pull request's own run keeps the
checks' outputs, and a second run of the default branch makes the
receipt from them and posts it. The code had two reviews and is
merged; its eight expectations for this machine pass. On GitHub, with a
fork in an organisation the owner made, a fork's pull request got its
receipt as one comment, the same bytes as a receipt made here from its
run's files, and made-up files of a fork put nothing outside a code
span in the 3 of 3 cases that made a comment, as GitHub rendered them;
files the tool refuses and files of another commit got none. The
step's rule is not met to the letter: one part was not tried, the
owner's approval of a fork's run, since the owner's account opened the
pull requests (`experiments/phase3-step9/REPORT.md`). The owner left
step 9 there and set what comes next (decision 33). Phase 4 has begun.
Its step 1 is built: one command, `regression/run.py`, runs 56 cases
with the tool as it is and compares each output with a kept file. In a
new clone 56 of 56 were as expected in 12 minutes, two runs gave the
same bytes, and each of ten patches that put a fault into the tool
made a case differ. Its rule is not met to the letter, in two places:
one sentence of its third expectation was wrong, and one of the ten
faults could not be made as worded, so 9 of 10 were produced and
caught (`experiments/phase4-step1/REPORT.md`). The owner took it as
enough to check the next step with (decision 34). Step 2 is fail-before
by itself: a repository names the checks it wants, the setup leaves the
mutation tool out when it is not asked for, and the check says how long
its parts took. It is built and passes its expectations for this
machine, with the set of checks at 61 of 61 as expected and no file of
what it expected before changed; a review from outside made eight
findings, which are put right. On GitHub it took two trials. In the
first, with fail-before alone the job ran as asked and kept the same
output as this machine, both times, but the two runs with both checks
kept other outputs, one of them naming a test of this step that times a
command and failed by chance on the runner. Those tests were changed,
and in a second trial, written down before it ran, all four runs kept
this machine's output byte for byte. With fail-before alone the setup
is under half of the job, 4 of 4, and the rest is the project's own two
builds and two runs of its tests. Put to the owner: a test that fails
by chance is named as noticing the change, and a job stopped at its
limit of 45 minutes keeps nothing
(`experiments/phase4-step2/REPORT.md`). Step 2 is merged, and so is step
3 (decision 35): a replay of 24 merged pull
requests of Phase 0's three packages, chosen by rule, in which the
owner says of each receipt what they would have done with it. Its
rules were written first, with three addenda before any row was run,
two of them after a review from outside. 22 of 24 rows gave a receipt
and 2 did not end in 40 minutes. The owner would act on 3 of 24, read
less for 3, and do nothing with 16, and found something wrong in 1. By
the rule no outside project is asked yet, and the next step is about
which pull requests the checks are worth running on
(`experiments/phase4-step3/REPORT.md`; decision 36). Step 4 is that
step, and the owner took its scope and order as proposed (decisions 37
to 39). It is merged (pull request 19, `48aa095`, 2026-12-24), in four
parts: an early end where there is nothing to judge, a receipt that
leads with what no test noticed, one deadline for both checks with the
logs always kept, and the line a removed call starts on. They were
reviewed for correctness, and then for what a pull request from a fork
can do to them, and at the head that was merged the whole set of
`regression/` gave 84 of 84 as expected on another machine. Two things
were left then. The receipt did not say that a comment in the source can
tell the mutation tool to leave code out. And where fail-before gave no
answer, it did not say which files were to be undone, nor, with small
changes listed, that lines only removed and files that are not Swift are
not looked at. Both are put right on the branch `phase4-step4-closeout`,
which is reviewed and merged (pull request 20, `d152420`, 2026-12-24).
On the other machine the whole set was
run twice for it and gave 83 of 84 each time, not 84. At `a2e3f28` one
case differed: a test the branch had added failed, since a time limit in
it came too early. That test and one more of its kind are put right. At
`17a1461` no case differed and one is unknown, since `sandbox-exec`
could not be used there that time. The owner chose to open the pull
request with both runs written down. The two ideas for speed wait for a
machine that runs macOS 27 (decision 40), since the one the measurement
ran on could not load the large package's tests. The step does not show
that a reviewer acts more often: that takes a second sort, of pull
requests the tool was not built against
(`experiments/phase4-step4/REPORT.md`). Next: a trial pull request, not
to be merged and not opened yet, that is to show whether a run on GitHub
that succeeds keeps its logs (the second half of Z8, still unknown), and
then the owner's choice between that second sort and the test that fails
by chance. What an agent is to know before it works here is committed,
in `AGENTS.md` and `CLAUDE.md` (decision 32). A
README is added, and a workflow from a fork now waits for the owner's
approval for every outside contributor (decision 28). Update this line whenever the state changes, so the file stays the place to start from.

This file is the brief for whoever picks the project up, agent or human, with no
other context. It records what we are building, why, what is already known, and
what to do first.

## What this is

A command-line tool, later a GitHub Action, for Swift pull requests. It answers
one question for the reviewer: **which lines of this change could be wrong
without any test noticing?**

It does that with two checks and one report:

1. **Changed-line mutation.** Make a small deliberate break on each changed
   source line, run the tests that could reach it, and list the lines where no
   test failed.
2. **Fail-before.** Undo the PR's source change while keeping its tests. If the
   tests still pass, they do not prove the change did anything.
3. **Receipt.** One short report of what was checked, what was caught, what was
   missed, and what could not be checked at all.

The name: a tell-tale is the strip glued across a crack in a wall, which snaps
if the wall moves. A good test snaps when the code moves. The tool checks
whether the tests are tell-tales.

## Why this, and why Swift

Agents write code faster than people can review it. Review gets faster only
when the reviewer reads evidence in place of the diff. The evidence has to be
stronger than "the tests passed", because agents write tests that pass without
checking much. One 2026 study of about 86,000 agent-PR test changes reports
that 80% barely verified results or did not at all (arXiv 2606.18168; we have
that figure secondhand from the issue linked under prior art).

A survey on 2026-12-08 found where the gaps are:

| Area | State | Closest work |
|---|---|---|
| Receipt formats | Crowded | in-toto test-result predicate, attested, showwork, Repro, PDD Kit |
| Mutation on changed lines, JVM | Done, commercial | Arcmutate |
| Mutation on changed lines, JS, Rust, PHP | Flags exist, teams wire their own | Stryker, cargo-mutants `--in-diff`, Infection |
| Mutation on changed lines, Swift | Open | Small forks only |
| Fail-before as a reusable deterministic check | Open | Repo-local scripts; Apex verify uses a model |
| Honest reporting of what was not checked | Open, and others have tripped on it | See "lessons" below |

So the product is the Swift evidence, and the receipt is only its output
format. Do not invent a receipt standard.

## Design principles

Each of these comes from a failure seen in someone else's project.

- **Report observations, leave verdicts to policy.** The tool says "3 new tests
  fail without the fix, 2 changed lines have surviving mutants". Whether that
  blocks a merge is a team setting, added later.
- **Unknown is never pass.** A line with no mutant generated, a mutant that did
  not compile, a test target that would not build, a timeout: each is reported
  as unknown with its reason. One project's PR comment said 100% when it had
  run two mutants and skipped about 46 new logic lines (agaric #3691). Every
  count needs its denominator: changed lines, lines mutated, killed, survived,
  unknown.
- **No model in the verdict path.** Same input, same output. A model may be
  used later to suggest a test for a survivor, never to decide a result.
- **The author cannot edit the judge.** Configuration is read from the base
  branch, and the receipt is produced by CI, not by the agent that wrote the PR.
- **A receipt proves the tests are sensitive to the change. It does not prove
  the tests assert the right behaviour.** The reviewer still reads the expected
  values in the tests. The honest promise is "read 30 lines, not 300".

## One engine for both checks

Both checks are the same operation: start from the PR's head, apply an edit to
the source, build, run the affected tests, and classify.

```
evaluate(edit) -> killed | survived | invalid (did not build) | timeout
```

- A mutant is an edit to one changed line.
- Fail-before is the edit "revert all of the PR's non-test changes". (Since
  step 9 of Phase 1, a changed file that belongs to no target is not
  reverted either.)
- Reverting one hunk at a time sits between the two, and may help when the
  whole revert does not compile.

Build this operation once. Line-level results and the receipt follow from it.

## The known hard problem

A Swift test target compiles as one module. If any new test refers to an API
that the PR introduced, the whole target fails to build once the source change
is reverted, and no test runs. So fail-before can only work for fixes and
changes to existing behaviour. For new features only mutation applies.

Phase 0 measured how often this happens: 6 of 44 fix PRs (14%) and 7 of 9
feature PRs (78%). In every case the compile error was in a test file that
referred to a declaration the PR added or changed.

## Phase 0: feasibility experiment (done)

The text below is the brief as written before the experiment, kept because it
holds the decision rule. The result follows it, and the full report is
`experiments/phase0/REPORT.md`.

**Question.** In real Swift projects, when a fix PR adds or changes tests, do
those tests fail on the pre-fix code, and how often can we find out at all?

**Sample.** At least 20 merged PRs from at least 2 public SwiftPM packages.
Pick packages that:

- build and test with plain `swift build` and `swift test`, no Xcode project;
- run their tests in a few minutes;
- have fix PRs from the last 12 to 18 months that touch both source and test
  files, so the installed toolchain still builds the base commit.

Candidates, not yet checked against these criteria: `apple/swift-argument-parser`,
`apple/swift-collections`, `apple/swift-algorithms`, `swiftlang/swift-markdown`.
These are carefully tested libraries, so they flatter test quality. That is
acceptable here, because the question is mechanical: does the reverted build
compile. Add an application-style package if time allows.

**Method, per PR.**

1. `head` is the merge commit and `base` is the state of the target branch just
   before it. For squash merges that is the first parent. Rebase merges with
   several commits need the compare range instead; skip them if that is fiddly.
2. Controls: `base` builds and passes, `head` builds and passes. If either
   fails, record category D and move on.
3. Treatment: `head` with the PR's non-test changes reverted. Build the tests.
4. If the build fails, record C. Then retry at finer grain (revert one source
   file at a time, or keep one test file at a time) and record whether any
   narrower variant builds.
5. If it builds, run the tests and compare each test's result with `head`. A
   test that passes on `head` and fails here is a witness. Record whether it
   failed on an assertion or by crashing.
6. Record wall time for every build and test run.

**Categories.**

- **A**: at least one witness fails on an assertion.
- **A2**: tests fail only by crashing.
- **B**: the build succeeds and every test passes. Nothing proves the fix.
- **C**: the test target does not build.
- **D**: a control failed, or the infrastructure did.

**Decision rule, fixed before running so the result cannot bend it.**

- If at least half of the usable PRs build under treatment (A, A2 or B),
  fail-before is a first-class check in the first version.
- If C is the majority, fail-before ships as best effort, reported as "not
  determinable" when the target does not build, and per-hunk revert becomes the
  first experiment of Phase 1.
- Report B's share either way. It is the number that says whether tests on
  merged fixes prove anything.

**Output.** `experiments/phase0/results.jsonl` with one record per PR (repo, PR
number, base, head, category, witness test ids, failure text, durations,
notes), and `experiments/phase0/REPORT.md` with the counts, three worked
examples, and a recommendation.

**Practical notes.**

- The harness is throwaway. A stdlib Python script or shell is fine.
- `swift test` can write JUnit-style results (`--xunit-output`), which is
  easier than parsing console text. XCTest and Swift Testing report
  differently, and flag behaviour varies by toolchain, so check
  `swift test --help` on the installed version first.
- Use `gh` for PR metadata and plain `git worktree` for checkouts.
- If the harness eats more than half the day, cut the sample to 10 and report.

## Phase 0 result (2026-12-08)

60 merged PRs from swift-argument-parser, swift-collections and swift-markdown:
47 fixes, 9 features, 4 others.

- **Decision: fail-before is a first-class check.** With the fix reverted the
  test target still built for 38 of 44 usable fix PRs (86%), and 41 of 57
  usable PRs overall (72%). The rule asked for half.
- In 35 of those 38 fix PRs a test then failed: 26 on an assertion, 9 only by
  crashing.
- In 3 of 44 fix PRs (7%) everything passed without the fix. All three were
  configuration problems: the fix or the test only bites with a compiler flag
  or package trait that the run did not use.
- Features mostly cannot be checked this way (7 of 9 did not build).

Three requirements for the engine came out of it:

1. **Do not trust an incremental build after a source edit.** After an edit
   to only the body of an `@_alwaysEmitIntoClient` function, an incremental
   build finished and the tests passed as they had before the edit. Touching
   the test file and building again made them fail. The likely cause is that
   a copy of the old body stayed in the test module; no trace confirmed it.
   This produced a false "all tests pass" in the experiment and would produce
   false surviving mutants.
2. **Run in the configurations the project's CI uses**, not only the default.
   swift-collections compiles 335 of its 1,239 tests only with traits that are
   off by default. If the PR changed test files and none of the changed tests
   ran, the result is "not determinable", never "passed".
3. **Compare every test in scope**, not only tests the PR adds. In 9 of 37 PRs
   the only tests that failed were ones that already existed.

## After Phase 0

**Phase 1: changed-line mutation.**

Step 1, the rebuild rule, is done (2026-12-08). Full report:
`experiments/phase1/REPORT.md`. On 16 real edits to swift-collections:

- A plain incremental `swift build` gave test results different from a clean
  build for 2 of 16, both times a test passing that should have failed. Both
  edits were to `@_alwaysEmitIntoClient` bodies. A two-target package
  reproduces it, and also for `@_transparent`.
- Deleting the build folder first (a 23-second build) is the reference.
  Touching every file of the targets that depend on an edited one (median
  build 11 seconds, up to 31) agreed with it 16 of 16 times.
- `-disable-incremental-imports` does not help (14 of 16, the same two).
  `--build-system native` agreed 16 of 16 times, but it is deprecated, and in
  the two-target package it goes stale on `@_transparent`. Its log shows no
  test file recompiled for the two edits that went stale under the default
  build system, so why it came out right there is not known.
- What causes the stale result was not established. The report describes
  what was built and which tests then failed.
- A hand-written runtime switch, declared `@usableFromInline` or `public` and
  built from an empty build folder, turned one mutant on and off correctly in
  the function that went stale. With the default build system, renumbering
  the switch in an already instrumented build and rebuilding on top left the
  tests answering to the old number. The native build system got that right.

Rules for the engine that follow. Each is a policy chosen to be safe, and
each says what it rests on:

1. **Compile mutants once behind a runtime switch, from an empty build
   folder.** This rests on one hand-written switch for one mutant, in the
   function that went stale, under the default build system. Step 1 did not
   test generated switches, many switches in one build, or a shared build
   that fails; step 2 saw all three in SwiftMutator. Before any mutant is
   judged, the instrumented build
   with no mutant selected has to give the test results of the uninstrumented
   build. If it does not, nothing is reported.
2. **Record whether the selected mutant's own code ran, and let that record
   decide what may be said.**
   - Killed: its code ran and a test failed that passes with no mutant
     selected. The record has to name the mutant, not only say that some
     switch ran. Naming mutants by their content (file, range, replacement)
     and not by a position in a list keeps a stale copy from answering for a
     different mutant.
   - Survived: its code ran and a complete test run passed.
   - Not reached by any test: its code did not run, and all of these hold:
     the build was from an empty folder, the test run was complete in the
     stated configuration, and the record is shown to work in that build (a
     mutant known to be reached reports that it ran).
   - Not determinable: everything else. That includes a mutant left out
     before running because a coverage step called its line uncovered, until
     the coverage data is shown to be right for bodies compiled into other
     modules. The survey could not establish that.

   Step 3 found what SwiftMutator's record is a record of: the block its
   switch wraps was entered, which is often a whole function body. So with
   that tool "its code ran" means "its block was entered". "Not reached"
   stands as written. "Survived" also held mutants below a return that
   every test takes, which no test ran. Step 4 moved those to "not
   reached", with line coverage of the unchanged project's test run: a
   survivor whose line did not run at all is not reached.
3. **Any step that edits source and rebuilds deletes the build folder
   first.** That covers the fail-before revert and a mutant that cannot sit
   behind a switch. It is the conservative choice, not a proof. It holds only
   if the folder deleted is the one the build writes to and the tests are
   launched from (a custom scratch path moves it), and the test run still has
   to be shown complete.
4. **Never build on top of an instrumented build folder.** It was shown wrong
   in one case: the switch renumbered, under the default build system. It was
   not shown wrong when the instrumented source is unchanged, and the native
   build system got the renumbered case right. The rule is kept for all
   cases, because the engine cannot cheaply tell them apart.

The experiment shows that the cheaper paths can be wrong, not how often they
are.

Pending: report the stale build upstream. Done for it on 2026-12-09:
`experiments/phase1/minimal_repro.py` gives the same table on the main
snapshot of 2026-12-07 as on Swift 6.4.2, and a search of four swiftlang
repositories found no existing report. The draft waits for the owner to
read. It describes what was observed and leaves the cause to the
maintainers.

Step 2, the trial of SwiftMutator, is done (2026-12-09). Full report:
`experiments/phase1-step2/REPORT.md`. The checks and the decision rule were
written first (`PROTOCOL.md` in that folder). On two merged
swift-collections PRs (31 mutants, ten runs) and a 17-mutant package made
for the outcomes the PRs did not show:

- A mutant in the `@_alwaysEmitIntoClient` body that went stale in step 1 is
  reported killed, with its code recorded as having run.
- Every mutant the tool lists has exactly one result, with the coverage step
  on or off. Package traits reach its builds and tests.
- Five of five verdicts agree with a hand check from a clean build. Killed
  or survived never differed between runs of the same mutant. In the made
  package, 17 of 17 mutants came out as the source dictates: killed,
  survived, code not run (`passed` with `activated: false`), timed out, does
  not compile, and one killed by a Swift Testing test.
- 27 mutants took 321 seconds with the tool's default settings: 42 for the
  one build and baseline, then 6.6 seconds for a killed mutant and 13.6 for
  a survivor.
- **One check failed.** The results file cannot tell a mutant killed by a
  failed test from one killed by a crash. Three mutants do both, and the
  tool's label for them changes with its settings, in both directions.
- When the shared build fails, the tool takes the mutant at fault out and
  builds again in the same copy. That is what rule 4 forbids. The remaining
  mutants came out right in the one package where it was seen.

**Decision (owner, 2026-12-09): wrap SwiftMutator.** The rule fixed in
advance says: with that check failed and no flag that removes the failure,
do not wrap. The report says the check was wrong: "killed by a failed test"
and "killed by a crash" are not exclusive, so no results file could pass it,
and the classes this plan asks for (rule 2: killed, survived, not reached,
not determinable) do not include how a mutant was killed. On those four
classes the tool was right every time it could be checked. The owner read
both and chose to amend the check to the four classes and wrap, rather than
apply the rule as written and write a mutator. The rule was set aside in the
open, by the owner, after the result was known; `PROTOCOL.md` stays as it
was written, and the report keeps both the rule's answer and the reason it
was not followed.

Step 3, the wrapper, is done (2026-12-09). Full report:
`experiments/phase1-step3/REPORT.md`. What it had to reproduce was written
first (`ACCEPTANCE.md` in that folder). `telltale mutants` is a Swift
package at the root with no dependencies.

- It reports each mutant on a changed line as killed, survived, not reached
  or not determinable, and counts the changed lines: with mutants, code with
  none, blank or comment.
- On the two swift-collections PRs it gives the trial's answer for each of
  the 31 mutants. On the fixture it gives 7 killed, 3 survived, 2 not
  reached and 5 not determinable of 17, as its source dictates. That is
  what the acceptance runs show: these outcomes on this sample. The rules
  below are the design's, and the unit tests hold them case by case.
- It uses the tool's plan path (`mutate-without-running`, then
  `run-without-mutating`), which stops at a compile error, and refuses to
  judge when a build is not in the folder it made for it. So no verdict
  comes from a build on top of another (rule 4). When the build fails, the
  line of the mutant at fault is left out and everything starts again from
  a new clone.
- The code under test is never edited, and the commit keeps its name. The
  tool is told which lines to mutate through a base commit the wrapper
  makes in the clone and grafts under the commit.
- It takes the tool's word for nothing it can check: a kill needs a baseline
  test that failed or was cut short in the mutant's own log, and a pass
  needs every baseline test by name and outcome.
- Three reviews found ways to a wrong verdict in the first version, one of
  them by an ordinary `--scratch-path`, two ways to lose a file in the
  second, and in the third that the tool's record of running is of a block
  and not of the changed line. The report lists the findings and what
  changed.
- One expectation was too broad as written: the output cannot be free of
  every absolute path while it records the test arguments the user gave.

Step 4, line coverage, is done (2026-12-09). Full report:
`experiments/phase1-step4/REPORT.md`, with its expectations in
`ACCEPTANCE.md` there.

- The wrapper's run of the unchanged project gathers coverage. A mutant
  that would be "survived" is "not reached" if no code on its line ran.
- A line is read stretch by stretch, from the points where the count
  changes. The count `llvm-cov` shows beside a line is 0 for some lines
  that ran, and a review showed mutants called "not reached" because of it.
- Coverage is checked against the mutants before it is used: a killed
  mutant's line has to have run. Where a file's coverage says otherwise it
  is not used. The check is narrow, and a file can pass it and be wrong.
- Coverage is an aid with known holes. A count belongs to where code is
  written, and two reviews found code that runs while the place it is
  written in counts 0: a capture list, a nested function's default
  argument, a nested type's static property. The wrapper gives no answer
  for the shapes it knows. Each mutant carries `blockEntered`, the tool's
  record, and `ranInBaseline`, coverage's, so a "not reached" that rests on
  the weaker of the two can be told from one that rests on the stronger.
- In a package made for it, 6 mutants below a return that every test takes
  moved from survived to not reached. On #885 all 12 survivors are on lines
  of which some code ran.
- Coverage sees `@_alwaysEmitIntoClient` bodies: the four mutants of #888
  that tests kill are on lines it has as run. The plan was unsure of that.
- The coverage file `swift test` writes holds one test bundle's sources
  only. The wrapper makes the export itself over every bundle.

Step 5, fail-before in the tool, is done (2026-12-09). Full report:
`experiments/phase1-step5/REPORT.md`, with its expectations in
`ACCEPTANCE.md` there.

- `telltale fail-before` undoes the change's files but for its tests and
  the manifests, and compares the test run with the run that has the
  change, test by test. The commit without the change is made from git's
  objects and checked out by git. A first version put files back by hand,
  and a review made it remove a file outside the clone through a link.
- It gives one of four results: the tests notice the change, no test
  notices it, it does not build without the change, or not determinable.
  On four swift-collections pull requests, one of each kind, it gives what
  Phase 0 recorded. For the one that does not build, the expectation also
  named the test file with the error, and a later run named another file
  of the same target: that part of the expectation was too narrow.
- "No test notices" needs a whole run, and needs every test that a touched
  test file defines to have passed with the change. That is Phase 0's
  requirement 2, read from the file's text.
- It does less than Phase 0's harness: it does not go on after a crash, run
  a witness again, try a narrower revert, or build the base.
- The tests' output and the build's messages are now kept in files of
  their own. In one file, a message landed in the middle of a test's line
  and a test that passed was read as cut short.

Step 6, fail-before from the test runner's report, is done (2026-12-09).
Full report: `experiments/phase1-step6/REPORT.md`, with its expectations in
`ACCEPTANCE.md` there. It came after step 1 of Phase 2 (see decision 10).

- Both test runs are made with `--parallel --num-workers 1
  --xunit-output`, and which tests there are and which failed is read from
  the two files that writes. Without `--parallel` no file of XCTest's tests
  is written. With it each XCTest test has a process of its own.
- So a test that prints that tests failed, passed or did not end changes
  nothing. On one commit with such a test, step 5's tool gives "not
  determinable" and this one "no test notices".
- A crash in an XCTest test is that test's failure, and the tests behind it
  run: for swift-collections #885, two tests named and none left out,
  where step 5 had one cut short and 67 not run.
- The file for XCTest does not tell a test that skipped itself from one
  that passed. That is still read from the console, of the run with the
  change only, and it takes a test out of those that passed and does
  nothing else: the two runs are compared by their files. A first version
  compared them with the console's skips mixed in, and a review made a
  printed line cancel a true one.
- A test argument that starts with `@` is refused: `swift test` reads
  more arguments from such a file, which the change can have touched.
- When Swift Testing's process dies without the change, there is no file,
  or a part of one, and no test is named: not determinable, unless an
  XCTest test fails too. Step 5 named it from the console.
- The output's schema is `telltale.failBefore/1`, and the receipt reads
  that one and is `telltale.receipt/1` itself.

Step 7, fail-before after a second review, is done (2026-12-09). Full
report: `experiments/phase1-step7/REPORT.md`, with its expectations in
`ACCEPTANCE.md` there.

- SwiftPM's file has an XCTest test that skipped itself, or whose process
  ended with status 0 before the test did, as one that passed. So two runs
  could read alike in their files where a test no longer ran its
  assertion, and step 6 gave "no test notices" for that.
- Now the console of both runs is read for XCTest's own lines that a test
  passed and that it was skipped, and "no test notices" needs the two to
  say the same of every XCTest test. The console still only takes away: a
  test out of those that passed, or "no test notices" itself.
- An XCTest test passed with the change only if XCTest said so on the
  console, so a process that ends early with the change is no witness.
- Also: a report's path that cannot be cleared is not read from; a test
  declared over two lines or in backticks is found; the receipt refuses
  more counts that do not fit; `-vl`, `-ql` and `--show-codecov-path` are
  refused as test arguments, and `--disable-xctest` by fail-before.
- A review of the step took two of its additions out again. A name with
  an entry that did not pass was made a witness if enough of its entries
  failed, which rests on the two runs having the same tests. And a
  control character in a report was read as a space, which can make XML
  of what was none. Neither is in the tool.
- Eight of eleven expectations pass. Three fail as written, and none by
  a fault of the tool. One expected a failure's message with an escape
  character to be read: the report is then not XML, and with the default
  build system and more than one test target `swift test` leaves none at
  all, so the result is "not determinable". One expected
  a receipt of a made package to be the same bytes as one of an earlier
  run, and the package is of another commit each time it is made. One
  named unit tests for the two additions that were taken out.

Step 8, the tests of a touched test target from `swift test list`, is
done (2026-12-09). Full report: `experiments/phase1-step8/REPORT.md`, with
its expectations in `ACCEPTANCE.md` there.

- Where a change touches a file of a test target, every test `swift test
  list` has for that target has to have passed with the change. The text
  of test files is no longer read: three reviews had each found a
  declaration that reading missed.
- That is by target and not by file, so a filter that leaves out part of
  a touched target, or a test there that skips itself, stops "no test
  notices" wherever in the target it is.
- A change that touches a file of Swift Testing tests can now give "no
  test notices".
- With a verbosity the list has another form, which the first runs of the
  step found out. It is asked for without one.
- A review found that a switch which turns a test library off took that
  library's tests out of the list. It is asked for without that too.
- A change that undoes a source file of a target with test code anywhere
  in it, or in a target it depends on, is not judged: a test method
  inherited from a support library need not be in the file, or the
  target, that imports XCTest. Objective-C files are looked at too.

Step 9, a changed file that is no target's is kept, is done
(2026-12-10). Full report: `experiments/phase1-step9/REPORT.md`, with its
expectations in `ACCEPTANCE.md` there.

- A changed file that is no target's source or resource and in no
  target's folder is kept as the change has it, and the output lists it
  as `noTarget`. The receipt names such files and says that they were not
  undone.
- A test that reads such a file as its fixture is no longer a witness of a
  change to the fixture. And a file of that kind which the code reads is
  not tried: the reader is told which files those are.
- A package with a test target at its root is no longer stopped by a file
  that is nobody's.
- The schemas are `telltale.failBefore/2` and `telltale.receipt/2`.

Open after steps 3 to 9:

- The mutation check still reads the console, its own baseline and the
  mutation tool's logs, so a test that prints can move a mutant's verdict.
- The report has one entry for a test function. How many arguments a
  Swift Testing test ran with is not compared.
- A failing Swift Testing test whose message holds an escape character
  leaves no report that can be read, so it is never a witness. That is
  Swift Testing's doing and is known there: swiftlang/swift-testing issue
  1917, open. Nothing more is reported. When it is closed, try the case
  `escape-in-message` of step 7 again.
- The tests of a touched test target are held to have passed target by
  target. By file would give more results, and needs to know which file a
  test is in: a parser, or the list's longer form for Swift Testing.
- A test case class nested in a type is not run by `swift test
  --parallel`, though the report has it as passed. Such a package gets
  "not determinable". Reported upstream as swiftlang/swift-package-manager
  issue 10904.
- Two runs' consoles with each the other's lines printed into them still
  read alike.
- Fail-before refuses `--parallel` and `--num-workers`: it runs one test
  process at a time, which a large test suite pays for.
- When the change does not build without itself, nothing narrower is tried.

- On a line where only part ran, a mutant in the other part is still
  "survived".
- Coverage is of another build and another run than the mutants'. Code
  that behaves differently when coverage is gathered can be called "not
  reached" when it ran.
- The test for code that runs at another time than it is written in is a
  list of shapes on the source text. A parser would do it properly.
- A line is the unit of leaving out, so mutants that compile are lost with
  one on their line that does not.
- Flaky tests are not handled.
- Swift Testing's log gives a test's name without its suite, so tests of one
  name are told apart only by how often the name occurs.
- How a survivor is worded in a receipt. 12 of 27 mutants survive on the
  lines of one merged fix, and some may sit in a guard that only saves work.
  The command-line summary says "no test noticed" and that this is not
  proof of a missing test.
- The work folder is left behind, about 1 GB for swift-collections.

The terms the wrapper was built to, from the trial, kept for reference:

- Never report how a mutant was killed. The tool's two labels for a kill
  are one class.
- Run the tool with `--skip-coverage`, on a scratch copy with no build
  folder, at a pinned commit of the tool. Record the commit and the binary's
  hash in the receipt. What the tool writes for a mutant its coverage step
  leaves out was never seen; that stays open, and the step stays off.
- List the mutants first (`mutate-without-running --skip-coverage`, about 2
  seconds). Match them to results by place, operator and the text before
  and after, not by the tool's identifier. A listed mutant with no result,
  or more than one, is "not determinable".
- Count changed lines too, and say which lines are counted. In #885 the 27
  mutants sit on 10 of 34 changed Swift lines. A changed line with no mutant
  is reported as that, and says nothing about its tests.
- Apply rule 2 to `outcome` and `activated`. Survived also needs a run that
  exited by itself with status 0 and the baseline's tests, each one passing.
  The tool's logs give a count of tests, not their names, so how to get each
  test's outcome is open. Timeouts and build errors are "not determinable",
  with the reason from the log.
- If the tool built again after a failed build, that run gives no verdicts
  (rule 4). The first problem of step 3 is how to get a run with no failed
  build when some mutants do not compile.
- Check the tool's baseline against a run of its own: the same tests, all
  passing.
- Never publish the tool's results file as it is: its header names the
  machine.
- Give the wrapper tests of its own, starting from the trial's fixture
  package.
- Decide how a survivor is worded. 12 of 27 mutants survive on the lines of
  one merged fix, and some of those may sit in a guard that only saves work,
  where no test could tell the difference.

The brief the trial was run from, kept for reference. A desk
survey (`experiments/phase1/TOOLS-SURVEY.md`) found it is the only one of
the four tools surveyed with a switch that compiles in inlinable bodies, changed-line scoping
and per-mutant output that keeps build errors, timeouts and not-covered
apart. Pin a commit, since it has no release. The trial must establish:

- that a mutant in an `@_alwaysEmitIntoClient` body which a test is known to
  catch is reported killed, with and without an existing `.build`;
- that its coverage step does not drop such a mutant;
- the time for about 30 mutants on a real PR with `--since --changed-lines`;
- that package traits reach every build and test invocation;
- what it reports when the one shared build fails, and whether each mutant
  then gets its own build error;
- that nothing it leaves out is lost: it can report a mutant as `passed` with
  `activated: false`, and can drop mutants in uncovered code before running
  them. A wrapper must never show either as survived or leave it out.
  Whether it shows "not reached" or "not determinable" follows rule 2.

If it passes, wrap it. If not, write the small mutator described below,
following the four rules above. (The outcome is above: one check failed,
the owner amended it, and the tool is wrapped.)

Optional, and cheap now that the harness exists: retry the 16 PRs that did not
build in Phase 0 with one hunk reverted at a time, and with only the hunks
inside existing function bodies reverted. The file-level variants already
found a failing test in 3 of the 16: two by reverting one source file, one by
keeping one snapshot fixture with all source reverted.

The original brief for the tool survey, kept for the questions it lists.
Before writing a mutator, try the existing
Swift ones on a sample repository: stock Muter, SwiftMutator, swift-mutation-testing
and Understudy. For each, find out:

- Does it run on a plain SwiftPM package without setup?
- Does it compile all mutants once behind a runtime switch, or rebuild per
  mutant? Rebuilding per mutant is too slow to use on a PR.
- How long do about 30 mutants take?
- Is there machine-readable output with file and line?
- What is the licence?

Wrap one if it is adequate. Otherwise write a small mutator with swift-syntax,
starting with a few operators: negate a condition, swap a comparison, flip a
boolean, replace a return value, remove a call whose result is unused.

A changed line that no test executes needs no mutant run. Report it directly
as "not reached by any test", which is the plainest case of a line no test
would notice. Keep it apart from "survived", and only say it when the
coverage data comes from a fresh build in the configuration being reported.

**Phase 2: the receipt.** Step 1 is done (2026-12-09). Full report:
`experiments/phase2/REPORT.md`, with its expectations in `ACCEPTANCE.md`
there and three receipts in `outputs/`.

- `telltale receipt` reads the two checks' outputs for one commit and
  writes `receipt.json`, `receipt.md` and `receipt.sarif`. It builds
  nothing and gives no verdict.
- A changed line is as its worst change: unnoticed, else not determinable,
  else proven. A line on which nothing was tried is none of the three.
- For swift-collections #885: 34 changed lines, 10 with changes listed, 2
  proven and 8 unnoticed; and tests fail without the change.
- Text that is not the receipt's own, such as a file's name or a line of
  the project, is always a code span in the summary, so it cannot make a
  link or a heading there.
- Nine of ten expectations pass. R9 asked for each mutant's column in
  SARIF. The mutation tool's column counts bytes and SARIF's does not, so a
  result is placed on its line only. To give the column, `telltale mutants`
  would have to record it in SARIF's unit.
- Not done: the in-toto statement, whose predicate has to say passed,
  warned or failed and has no place for "not determinable" (it waits for
  Phase 3, decision 14); and one command that runs both checks and writes
  the receipt.

Step 2 (2026-12-09) is the owner's two decisions on the words, 11 and 12.
Report: `experiments/phase2-step2/REPORT.md`.

- The second section of the summary is headed "With a small change on
  each changed line".
- A test passes in a receipt: "With the change, 129 of 129 tests pass."
  Nothing else does. The rule that checks it looks at which thing the word
  comes after in its sentence, and is a rule about words only.
- `receipt.json` and `receipt.sarif` are as they were, byte for byte.

The brief for the phase, as first written: One JSON file plus a Markdown
summary that fits on one screen. Also emit SARIF, so GitHub shows survivors as annotations in the
diff, and an in-toto test-result statement. Sections: commands run and their
results, lines proven, lines unnoticed, not determinable (with reasons).

**Phase 3: GitHub Action.** Step 1 is done (2026-12-10). Full report:
`experiments/phase3/REPORT.md`, with its expectations in `ACCEPTANCE.md`
there and the record of its runs in `runs/`.

- `.github/workflows/telltale.yml` runs for pull requests of the
  repository's own branches. The tool, the two scripts in `action/` and
  the configuration, `.github/telltale.json`, are the base branch's, taken
  by its name, so a pull request cannot change how it is checked.
- It posts the receipt's summary as one comment and changes that comment
  on later runs. It marks the lines no test noticed on the diff, ten at
  most. A finding never fails the run.
- The runner's own Swift does not build the mutation tool. The workflow
  installs the release the checks were made with, 6.4.2.
- Fail-before judged no change to this repository until test code was
  told by an import: the tool's own code names XCTest in strings.
- Two faults showed on GitHub. A second run made a second comment,
  since a workflow's token may not ask who it is. And the commit a pull
  request's event names as its base is the one it was opened against,
  which the base branch leaves behind.

Open after step 1:

- Pull requests from forks: a second workflow that is trusted to post.
- A run on the default branch that makes the caches, so that the first
  run of a pull request does not build the mutation tool for six minutes.
  Done in step 2, below.
- A receipt of a change to no source file should say so in a sentence.
- Using the workflow from another repository, which needs this one to be
  public or a token to read it.
- A policy in the base branch, and with it the in-toto statement.

Step 2 is done (2026-12-10). Full report:
`experiments/phase3-step2/REPORT.md`.

- `action/setup/action.yml` is the one place for what a runner needs: the
  Xcode, the pinned Swift release, the mutation tool at its pinned
  commit, and the keys and paths of the two caches. Both workflows use
  it, the one for pull requests from the base branch.
- `.github/workflows/caches.yml` runs it on the default branch when a
  push there changes it, and when started by hand. A pull request's run
  then reads both caches: 2 minutes 15 seconds for one, against 8 minutes
  51 seconds for one without them, both of a change to no source file.
- Five of six expectations pass. The first run that was to make the
  caches kept none, which fails the third: a download with no limit took
  twenty minutes, and the run was cancelled from outside as one that
  hung, which it did not. The download has limits now, and the run that
  the push of that change started kept both caches.
- A run in progress is read on GitHub's page of its job before it is
  cancelled: the API gives its log only when it has ended.
- Twice, a merge commit with a plain message started a run though the
  commits inside it had the mark that starts none.
- GitHub no longer counts a private repository's runs in minutes with a
  multiplier. It takes them, at a price a minute, from an amount that
  comes with the account. What this repository was billed was not read.

Open after step 2:

- A cache not read for seven days is removed, and a new Xcode on the
  runner changes the key of one. `caches.yml` starts for neither. A run
  on a schedule would make such gaps shorter for the price of a run a
  week: the owner's to decide.
- The three actions the workflows use are of a version GitHub warns
  about.
- The two checks take a minute to say that a change to no source file
  has nothing to check. With the sentence the receipt should say that in,
  above, this is one step. Done in step 3, below.

Step 3 is done (2026-12-10). Full report:
`experiments/phase3-step3/REPORT.md`.

- Both checks sort the files of the change before they build, by the
  package's description, which takes a second. `telltale mutants` ends
  there if no changed line is in a source file, and
  `telltale fail-before` if nothing would be undone. The two ask
  different things, and a change can end one early and not the other.
  Where no source line changed, the receipt's part for the check that
  changes lines is one sentence, with no list and no table.
- On GitHub, a pull request that changes no source file: 5 seconds for
  the two checks, and 1 minute 19 seconds for the job. The last such run
  before this step, of another pull request, took 67 seconds and 2
  minutes 15. One run of each.
- Nine of ten expectations pass. The sixth says that `telltale mutants`
  ends with status 1 on a manifest that does not compile, as before. It
  ends with 2 and no output, before this step and after it.
- For a change that ends early, telltale no longer says whether the
  project builds, whether its tests pass, or whether the mutation tool
  fails when started. And the files are sorted by the manifest the commit has: what a
  run of the tests writes over it is no longer seen.
- This step's own pull request, of 152 changed source lines, took nine
  and a half minutes, eight and a half of them the two checks, with 66
  small changes tried. The guess before it, from runs of changes to no
  source file, was three to five.

Open after step 3:

- A manifest that does not compile: `telltale mutants` ends with status
  2, and by the script a workflow's run then fails with no receipt.
  "Nothing judged, the unchanged project does not build" would be the
  receipt's to say. Not tried on GitHub.
- The function that runs a whole check has no unit test, in either
  check: no test file makes a `MutantsRun` or a `FailBeforeRun` and runs
  it. In the receipt of this step's own pull request, 31 of the 34 lines
  no test noticed are in those two functions. And no unit test asks for
  the sentence that `telltale mutants` prints for a change with no
  source line: that test is added in step 4, below.
- telltale is built from the base branch in every run for a pull
  request: 42 of the 79 seconds of the one run with nothing to check.
  Done in step 4, below.
- A change to tests only was tried on this machine and not on GitHub.
  Step 4's own pull request changed a test file and no source file, and
  its run gave the sentence and "nothing to undo".
- The list of build errors that `telltale fail-before` gives for
  `apple/swift-collections` pull request 827 differs from run to run,
  with this step's tool and with the one before it. A shorter list came
  in 4 of 8 runs of this step's and in 1 of 8 of the other, which does
  not say whether the step has a part in it. The result was the same in
  all sixteen.

Step 4 is done (2026-12-11). Full report:
`experiments/phase3-step4/REPORT.md`.

- `action/setup/action.yml` builds telltale from the repository it is
  in, or takes it from the cache, and gives its path. The key is made
  of git's names for every manifest SwiftPM may choose,
  `Package.resolved` and `Sources/`, with the toolchain's: a report
  keeps it, a change to the tool does not. `caches.yml` also starts
  when a push to the default branch changes those files.
- `telltale.yml` keeps the step that builds telltale, for a base branch
  whose setup does not: the workflow is the pull request's own and the
  setup is the base branch's.
- On GitHub, a pull request that changes no source file: 44 seconds for
  the job, with telltale from the cache, where step 3's run took 79 and
  built it. One run of each. All eight expectations pass.
- A unit test asks for the sentence of a change with no source line,
  written out.

Open after step 4:

- The two checks took 13 seconds in the run with telltale from the
  cache, and 4 and 5 in two runs that built it first. A guess, not
  tried: the first compile of a manifest on a fresh runner. Seen again
  in step 5, below.
- The receipt cuts a long reason into two code spans. Done in step 5,
  below, for a reason whose line fits; one that does not is still cut.
- A run with nothing to check now spends half its time on the setup,
  most of it fetching the toolchain's cache of 1.3 GB.
- A telltale from the cache has not yet checked a change with source
  lines, and the start of `caches.yml` by a change to `Sources/` alone
  has not been seen. Both seen in step 5, below.

Step 5 is done (2026-12-11). Full report:
`experiments/phase3-step5/REPORT.md`.

- A reason after "Not determinable." or "Nothing was judged." is one
  code span where the whole line fits in the summary's width, 150, now
  named once as `Receipt.lineWidth`, and cut as before where it does
  not.
- `Receipt.code` counts backticks by Unicode scalar, as Markdown does. A
  backtick with a combining mark after it is one Swift character that
  is not "`", and it ended a fence of one early, so that what followed
  in the project's text could be read as Markdown. That was so before
  this step, for any quoted text. A review of the code found it.
- Of 151 receipts of every kept output of the two checks, made by
  main's tool and by this step's: 75 made by both, the same
  `receipt.json` and `receipt.sarif` in 75, and 7 summaries different in
  one reason line each. 76 refused by both alike.
- On GitHub: this step's own pull request, with source lines, was
  checked by main's telltale from the cache and gave the verdicts it
  gave on this machine: 16 of 16 small changes, on 6 of the 24 changed
  source lines, of which 11 are blank or comment and 7 have no small
  change. Its merge started `caches.yml`
  through `Sources/` alone, which kept the key written down before. The
  next pull request read it, and its comment has the reason as one
  span.

Open after step 5:

- The two checks are slow when telltale comes from the cache: 7.5 and
  5.2 seconds, after 6.9 and 6.0 in step 4, against 1.9 and 2.5 where it
  was built on the runner first. 2 of 2 runs, against 1 of 1. Both
  checks are slow, not only the first, which does not fit something
  done once on a runner. Not looked into.
- Fetching the toolchain's cache took 37.3 seconds in one run, and 14.2
  to 20.4 in five others.

Step 6 is done (2026-12-11). Full report:
`experiments/phase3-step6/REPORT.md`. It changes neither the tool nor
the default branch's workflows.

- Wrappers of `git`, `swift` and `telltale` logged each call, and a
  sampler the process list. On this machine each check took about 1.5
  seconds for a change of one file, with `HOME` set to a new empty
  folder too, and up to 2.7 for this step's change of 11: the slowdown
  did not show.
- One run on GitHub, of pull request 27, which is not for merging: its
  own workflow ran the checks three times, with telltale from the
  cache. Pass A, as the workflow runs them: 8.456 and 7.165 seconds.
  Pass B, right after: 1.693 and 3.626. Pass C, after a build of
  telltale: 1.507 and 3.451.
- Of A − C, 10.663 seconds summed over the two checks, 10.611 were in
  `swift package describe`: 7.215 and 4.376 in A, 0.474 to 0.515 in the
  four after.
- In the slow describes the sampler saw `xcrun` start `xcodebuild` for
  each of five tools it looked up, and in the first a compile of the
  manifest of about 3.5 seconds. In the four fast ones, each in 2
  samples, it saw no `xcodebuild`. Given as seen, not as causes.
- The rule of "once or every time" says neither: fail-before in B was
  3.626, between its bounds, which were set on the whole check before
  the pull request's shape was known. Pass C's rule is not read, since B
  was not slow.

Open after step 6:

- Why `xcrun` started `xcodebuild` in the first two describes of a
  job, whether it stopped in the later ones or only ran too briefly to
  be sampled, and why the manifest's compile took 3.5 seconds in the
  first. Not known. A describe in the setup before the checks is not
  tried, and the run does not show that one would be enough.
- telltale looks whether a command has ended every 50 ms. The gaps
  between its calls came to 2.3 to 2.6 seconds of fail-before on a
  change of 11 files; how much of that is the wait is not measured.
- The setup took 106 seconds in step 6's run: 88.3 from "Cache hit" to
  "Cache restored from key" for the toolchain, where the six runs of
  steps 4 and 5 took 14.2 to 37.3, and about
  16 in `swift --version; xcodebuild -version`, where step 5's first run
  took about 4.

The brief for the phase, as first written: Run on pull requests, read
configuration from the base branch, post one comment that updates in place.

**Phase 4: what the receipt is worth to a reviewer.** The owner's order
(decision 33), after a review from outside found that no step so far
had asked whether a reviewer does anything with a receipt:

1. One set of checks that runs with the tool as it is, in a new clone,
   to be run after any change to the tool. Built (2026-12-13), report in
   `experiments/phase4-step1/REPORT.md`: `python3 regression/run.py run
   --tool <swift-mutator>`, 56 cases, about 12 minutes here. 41 of the
   47 cases that an earlier step kept an answer of give the same bytes
   now, and
   each of the other 6 is accounted for by a later step's report. Ten
   patches, each for a fault of a kind earlier steps found, were put in
   one at a time, and each made a case differ; four of the ten leave
   `swift test` passing, and one does not make the fault as it was
   worded. A review from outside made nine findings, which are put
   right. Not in it: a real package, and a run on GitHub.
2. Fail-before as a check that runs by itself, without the mutation
   tool, with the time it takes on a runner split into its parts. Its
   expectations are in `experiments/phase4-step2/ACCEPTANCE.md`.
   **Built** (`experiments/phase4-step2/REPORT.md`). A repository names
   the checks it wants under `"checks"` in `.github/telltale.json`, the
   setup leaves the mutation tool out when it is not asked for, and
   `telltale fail-before --times` says how long each part took. On this
   machine every expectation passes, with the set at 61 of 61. On
   GitHub a first trial did not meet the expectation that the check's
   output is the same bytes in every run: 2 of 4 runs kept another,
   because tests this step added failed by chance on the runner. The
   tests were changed, and in a second trial 4 of 4 runs kept this
   machine's bytes. With fail-before alone the setup was 18 to 46% of
   the job, and the builds and tests of the check 46 to 70%. Two
   reviews from outside made eight findings each, which are put right.
   Open after it: fail-before believes a test that fails by chance; a
   job stopped at its limit of 45 minutes keeps no output, receipt,
   comment or log, as the step's own pull request showed in the
   mutants check; a job that succeeds keeps no log of the checks; and
   what `ACCEPTANCE.md` named beforehand as not covered.
3. A replay of merged pull requests of public packages, with the rules
   written first, in which the owner sorts what the receipts show. No
   model sorts them.
   **Done** (2026-12-21,
   `experiments/phase4-step3/REPORT.md`): 24 rows, 22 with a receipt
   and 2, both of `apple/swift-collections`, that did not end in 40
   minutes. The owner's answers over the 24: act 3, lean 3, nothing 16,
   unreadable 0, no receipt 2; something wrong in 1 of the 22 sorted.
   "Act" and "lean" are 6 of 24, under the half the rule asks for, so
   by the rule no outside project is asked yet, and since "nothing" is
   the largest count the next step is about which pull requests the
   checks are worth running on. The owner acted only where a receipt
   listed a change that no test noticed, in 3 of 5 such receipts and 0
   of the other 17, and every "act" is in a pull request the tool was
   built against. Open after it: all 8 rows of
   `apple/swift-collections` took more than 446 seconds here, the time
   beyond which a row might not end in a job's time on a runner, at the
   largest ratio seen; the removal of a call of several lines is shown
   under the call's last line, which is what the owner found wrong; and
   fail-before's verdict is of all it undoes together, and not of each
   part, which the receipt does not say.
4. Whether an outside project is asked to try the tool: decided after
   the replay, by the owner. Not yet (decision 36). Before it comes a
   step that ends early where there is nothing to judge, has the receipt
   lead with what no test noticed, measures where the time goes on a
   large package, and puts right the small things steps 2 and 3 left
   open. **Merged** (2026-12-24,
   `experiments/phase4-step4/REPORT.md`), but for the speed: of the
   measurement on another machine only the builds and the lists ended,
   so four test processes in fail-before and four workers in the
   mutation tool wait for macOS 27 (decision 40). What the merged step
   left of its receipt is put right in a pull request of its own, merged
   on the same day (pull request 20, `d152420`).

**Later, not now.**

- Signals for weakened tests: tests deleted, skipped, or assertions removed. A
  PR that only weakens tests produces zero mutants and would otherwise look
  clean.
- Claims declared by the author as "claim, then test name", checked
  mechanically by the engine.
- A cheap first-stage rule set that decides which PRs get the expensive checks.
  This is where the original triage idea fits.

## Not doing

- No product whose only job is reordering the review queue. Reordering does not
  shorten the queue.
- No new receipt or attestation format.
- No JVM, JavaScript, Rust or PHP support. Those are served.
- No formal proofs. PDD Kit covers that end, for Rust.

## Prior art and lessons

Verified by reading the page unless marked secondhand.

Swift mutation:
- Muter, the established tool. Its stock build scopes by file, not by changed
  line (secondhand). One August 2026 evaluation of a Muter 16 source build
  killed zero mutants: https://github.com/JimWallace/Chickadee/issues/1447
- SwiftMutator, `--since <ref>` and `--changed-lines`:
  https://github.com/Joseph-Cursio/SwiftMutator/pull/176
- swift-mutation-testing: https://github.com/jwp23/swift-mutation-testing/pull/11
- Understudy, 3h50m down to about 15 minutes by scoping to changed lines:
  https://github.com/joeoct-oss/Understudy/pull/114

Mutation in review elsewhere:
- Arcmutate, the model for the reviewer experience (changed lines only,
  annotations in the diff, seconds to run):
  https://docs.arcmutate.com/docs/github/overview.html
- Google, mutants shown in code review, with rules to suppress useless ones
  such as logging lines: https://arxiv.org/abs/2102.11378
- A 100% score from two mutants: https://github.com/jfolcini/agaric/issues/3691
- Diff modes in other tools, and the blind spot for PRs that only weaken tests:
  https://specstory.com/learning/test-quality/diff-scoped-mutation-testing

Fail-before:
- Proposal that only assertion failures count, plus the 80% figure:
  https://github.com/agentic-templates/repo-template/issues/245 and
  https://github.com/agentic-templates/repo-template/issues/244
- A repo-local check that diffs collected test ids:
  https://github.com/ScottHysom/claude-plugins/pull/681
- Apex verify, model-written checks that must fail on old code, no Swift:
  https://github.com/apex-engine-dev/apex-verify
- Meta's generated tests that tell a diff from its parent:
  https://www.alphaxiv.org/abs/2601.22832

Receipts:
- in-toto test-result predicate:
  https://github.com/in-toto/attestation/blob/main/spec/predicates/test-result.md
- attested, whose README says a receipt does not prove the tests are any good:
  https://github.com/Praxso/attested
- Repro, a card with VERIFIED, FLAGGED or UNVERIFIABLE and a "Missing" list:
  https://github.com/DuhItzAniket/Repro
- PDD Kit, "the pull request works as a receipt", Rust only, prototype:
  https://githubnext.com/projects/pdd-kit/

Triage, for the later stage:
- opendrs, risk score and routing, no Swift: https://github.com/error-path/opendrs

## Working agreements

- Sample data comes from public repositories only. Do not run the tool on, or
  mention, private or employer repositories anywhere in this repo.
- Commit and push only when the owner asks.

## Decisions by the owner

2026-12-08:

1. Licence: MIT.
2. The repository starts private and is made public later.
3. The Phase 0 decision rule (half of usable PRs must build) stands.

2026-12-09:

4. Wrap SwiftMutator. Check M4 of the trial is amended from six classes to
   the four of rule 2, against the trial's rule as written. The wrapper never
   reports how a mutant was killed.
5. Merge with merge commits, not squashes: the order of commits is the
   record that expectations were written before code.
6. After the wrapper: line coverage, then fail-before in the tool, then
   Phase 2.
7. Coverage keeps changing a verdict, from survived to not reached, as step
   4 built it. The alternative, verdicts from the tool's record alone with
   coverage as a note, was offered and not taken. The output carries both
   observations, so the other reading can be made from it.
8. The receipt comes before fail-before is changed to read the test
   runner's own report. (Read from a two-word answer to a question that
   offered both orders. To be confirmed.)
9. The newest toolchain snapshot may be installed in the user's folder for
   the upstream report's check, and removed after. Done.
10. Item 8 was read wrongly. The answer it was read from had a slip of one
    character, and meant the other order: fail-before first. By then the
    receipt was written (step 1 of Phase 2). The change to fail-before
    follows it at once, as step 6 of Phase 1.
11. The receipt's words stand as step 1 left them, but for the heading of
    its second section, which becomes "With a small change on each changed
    line". They are looked at again when a receipt is first posted as a
    comment on a pull request.
12. R6 of the receipt is narrowed. The receipt may say that a test passes,
    as the test libraries do. Nothing else passes in it, and it still has
    no score.
13. No column in SARIF, so R9 of the receipt stays unmet. GitHub shows an
    annotation on its line. The column is added if the output of `telltale
    mutants` changes for another reason.
14. The in-toto statement waits for Phase 3. Its predicate has to say
    passed, warned or failed, and that is for a policy of the project
    under review to say, not for the tool.
15. The stale build is to be reported upstream, once the owner has read
    the report as it will be sent.
16. The rework of fail-before after its review gets a review of its own.
17. The owner read the report of the stale build and had it filed:
    https://github.com/swiftlang/swift-build/issues/2063
18. The rework after the review of step 7 gets a review too. And the
    missing report of Swift Testing's tests was to be written up for
    upstream: a search found it reported already, so nothing was filed.
19. Which tests a touched test target has is to be asked of `swift test
    list`, and no longer read from the text of its files (step 8). And a
    test case class nested in a type, which `swift test --parallel` does
    not run and reports as passed, is to be written up for upstream, for
    the owner to read.
20. A changed file that is no target's is kept as the change has it, and
    the output and the receipt say which files those are (step 9). Of the
    three ways put to the owner this is the second: what such a file is
    for is put before the reader and not decided for them. And the report
    of the nested test case class is filed:
    https://github.com/swiftlang/swift-package-manager/issues/10904

2026-12-10:

21. Phase 3 is tried on pull requests of this repository itself, on
    GitHub's macOS runners, with few runs: the repository is private and a
    run costs ten times its minutes. The tool may be run on this
    repository.
22. A finding never fails the check on a pull request. Only the tool not
    being able to run does. A threshold is for a later step, set by the
    project in its base branch.
23. The first step is for pull requests of the repository's own branches.
    One from a fork gets no comment until a second, trusted workflow posts
    it.
24. No run on a schedule makes the caches (owner, 2026-12-10). A pull
    request's run that finds none builds and says so, and the workflow
    that makes them is then started by hand.
25. After the caches, the next step is the change with nothing for the
    checks to look at: one sentence in the receipt, and no build (owner,
    2026-12-10).

2026-12-11:

26. The repository is made public. Its history was first written again
    without one file of working notes, which stays private, and with
    merge commits that name their branch, not a pull request. Commit
    ids, pull request numbers and run ids cited before this day are of
    the earlier history and are not in this repository.
27. Step 7 tries the workflow on a public package that is not this one:
    `apple/swift-argument-parser`, which Phase 0 sampled. It is a copy
    of that package in a new public repository under the owner's
    account, not a fork on GitHub, so that no pull request can go to
    the package by mistake; its licence is kept. Its pull requests
    replay merged pull requests of Phase 0's sample, whose answers are
    known. It keeps the upstream files and not their history: each
    branch is new commits that hold the files of an upstream commit,
    the owner's choice after the code was merged. It calls this repository's workflow as a
    reusable workflow, pinned by commit.
28. On the public repository, a pull request from a fork starts no run
    until the owner approves it, for every outside contributor and not
    only for one who contributes for the first time.

2026-12-12:

29. Step 7's rule on time is not followed as written. It said that if
    S9 fails on time, the next step is to limit what one job tries. S9
    failed on time by the bound on each check, four times its time on
    the owner's machine, which 4 of 10 checks went over. No job came
    near its own limit: the longest took 14 minutes 32 seconds of 45.
    The rule was written for a job too long for its limit, which is not
    what happened. The report keeps the rule and the failure as they
    are; only what follows from them is changed, here.
30. Fail-before's answer for the replay of pull request 964 of
    `apple/swift-argument-parser` is not a fault of the tool. Phase 0
    undid a file of helpers for tests that is in no test target, and the
    tests did not build. Fail-before does not undo such a file, since
    undoing it could change which tests there are, and says it cannot
    tell. Both say nothing is shown, and the tool's reason stands.
31. After step 7, first the receipt is shortened, so that the comment
    step 7 found too long fits one screen, and then comes the step for
    pull requests from forks. Where the runner's extra time goes is not
    looked into now: no job came near its limit.
32. What an agent is to know before it works here is committed, which
    changes decision 26 in one point: the file of working notes it kept
    private need not have been. `AGENTS.md` holds the rules, the layout
    and the commands for any agent, and `CLAUDE.md` takes it in and adds
    what is Claude Code's own. The earlier history stays where it is,
    and is not in this repository.
33. Step 9 of Phase 3 is left as reported, with the owner's approval of
    a fork's run not tried: trying it needs a pull request that an
    account other than the owner's opens. The fork in the organisation
    is kept for now. What comes next is the order put to the owner after
    the review from outside was read: a set of checks for the tool as it
    is, then fail-before by itself, then a replay that the owner sorts
    (see "Phase 4").

2026-12-13:

34. The set of checks of step 1 of Phase 4 is enough to check the next
    step with, though its rule was not met to the letter in two places:
    a sentence of its third expectation that was wrong, and one of ten
    faults that could not be made as worded. The set is not run on
    GitHub for each pull request for now. Reviews of a change are made
    with a newer model of the same reviewer from here on.
35. Step 2 of Phase 4 is merged as reported, and the replay follows
    it. The rows the owner's sort covers are all 24 of its sample,
    named before any of them was run.

2026-12-22:

36. Step 3 of Phase 4 is merged as reported, and its rule is followed:
    no outside project is asked yet, and the next step is about which
    pull requests the checks are worth running on.
37. The scope and the order of step 4 of Phase 4 are taken as proposed:
    the set of checks and the measurement on another machine, the early
    end, the receipt, the deadline and the logs, the removed call of
    several lines, and then what the measurement lets through.
38. For a change of comments alone fail-before is left out too, and not
    only the check that changes lines. What that loses, a test that
    reads a source's text or a line's number, is accepted, and the
    output says that no test was run. This turns round S5 of step 3 of
    Phase 3.
39. No column is added to SARIF now, though the output of `telltale
    mutants` changes in step 4, which decision 13 named as the time to
    add it.

2026-12-23:

40. Four test processes in fail-before, and four workers in the mutation
    tool, wait until the measurement can be made on a machine that runs
    macOS 27. The other four parts are built without it.
