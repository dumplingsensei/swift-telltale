# Phase 0 report: does a fix PR's test fail on the pre-fix code?

Run on 2026-12-08. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64, 12 cores.

## Result

**Fail-before works on most fix PRs, so it is a first-class check.** With the
fix reverted and the PR's tests kept, the test target still built for 38 of 44
usable fix PRs (86%), and in 35 of those 38 at least one test then failed. The
decision rule in `PLAN.md` asked for half.

It does not work for features. 7 of 9 feature PRs did not build once reverted,
because their tests call the API the PR adds. For those the tool has to say
"not determinable" and rely on mutation.

Three things turned up that the engine must handle, and they matter more than
the counts:

1. **An incremental build can report a pass that is false.** Details under
   "Stale builds" below. This also applies to mutation testing.
2. **The default build configuration can miss the PR's tests entirely.** In
   swift-collections, 335 of 1,239 tests only compile with package traits that
   are off by default.
3. **Every "nothing failed" result in the sample was a configuration problem,
   not a weak test.** There were three, and all three change category once the
   right flag is set.

## Sample

60 merged PRs from three SwiftPM packages, chosen by rule before anything ran:
merged into the default branch since 2025-06-08, at least one changed file
under `Sources/` and one under `Tests/`, at most 10 changed files, and the 25
most recently merged per package.

| Package | Matched the rule | Taken | fix | feature | other |
|---|---|---|---|---|---|
| apple/swift-argument-parser | 27 | 25 | 15 | 7 | 3 |
| apple/swift-collections | 80 | 25 | 23 | 2 | 0 |
| swiftlang/swift-markdown | 10 | 10 | 9 | 0 | 1 |
| Total | 117 | 60 | 47 | 9 | 4 |

`apple/swift-algorithms` was dropped: one PR matched.

The kind of each PR (fix, feature, other) was assigned by hand from the title,
and from the description for ten unclear titles, before the runs. "Other" is
three test-framework migrations and one revert. The labels are in
`sample.json`. The plan asked for fix PRs only; features and others were kept
as a contrast group because the runs turned out to be cheap.

## Categories

As defined in `PLAN.md`. Treatment means the merge commit with the PR's
non-test changes reverted.

- **A**: under treatment, at least one test that passes on the merge commit
  fails on an assertion.
- **A2**: tests fail under treatment only by crashing.
- **B**: treatment builds and every test passes.
- **C**: the test target does not build under treatment.
- **D**: a control failed (base or merge commit does not build or pass), or
  the infrastructure did.

## Counts

All 60 PRs:

| | A | A2 | B | C | D | Usable | Builds under treatment |
|---|---|---|---|---|---|---|---|
| swift-argument-parser | 13 | 0 | 0 | 11 | 1 | 24 | 13 of 24 (54%) |
| swift-collections | 11 | 6 | 3 | 3 | 2 | 23 | 20 of 23 (87%) |
| swift-markdown | 4 | 3 | 1 | 2 | 0 | 10 | 8 of 10 (80%) |
| All | 28 | 9 | 4 | 16 | 3 | 57 | 41 of 57 (72%) |

By kind:

| | A | A2 | B | C | D | Usable | Builds under treatment |
|---|---|---|---|---|---|---|---|
| fix | 26 | 9 | 3 | 6 | 3 | 44 | 38 of 44 (86%) |
| feature | 2 | 0 | 0 | 7 | 0 | 9 | 2 of 9 (22%) |
| other | 0 | 0 | 1 | 3 | 0 | 4 | 1 of 4 (25%) |

Fix PRs by package:

| | A | A2 | B | C | D | Usable | Builds under treatment |
|---|---|---|---|---|---|---|---|
| swift-argument-parser | 11 | 0 | 0 | 3 | 1 | 14 | 11 of 14 (79%) |
| swift-collections | 11 | 6 | 3 | 1 | 2 | 21 | 20 of 21 (95%) |
| swift-markdown | 4 | 3 | 0 | 2 | 0 | 9 | 7 of 9 (78%) |

**Decision rule.** "At least half of the usable PRs build under treatment."
Met for the whole sample (72%), for fix PRs (86%) and for each package. Not
met for features (22%).

**B's share.** 4 of 57 usable PRs (7%), 3 of 44 fix PRs (7%). See the next
section: none of the four is a case of tests that prove nothing.

## What the categories turned out to contain

### B: all four are explained

| PR | What happened |
|---|---|
| swift-collections #825 | The fix only matters when `COLLECTIONS_INTERNAL_CHECKS` is defined. With that flag the treatment does not build (it would be C). |
| swift-collections #829 | The new test passes without the fix unless `COLLECTIONS_INTERNAL_CHECKS` is defined. With that flag it crashes on an internal assertion (it would be A2). |
| swift-collections #830 | The fix only matters when the `UnstableContainersPreview` trait is off. The run had it on. With no traits the treatment does not build (it would be C). |
| swift-markdown #248 | A revert PR. It removes two tests and adds none, so there is nothing to fail. |

The three follow-ups were run by hand and are recorded in the `follow_up`
field of `results.jsonl`. The categories in the tables are the ones measured
in the stated configuration and were not changed afterwards.

#829 is the one to remember. Its new test passes with the fix reverted in the
configuration that was run (debug, all traits), and only the internal-checks
flag makes it fail. No job in the package's pull-request workflow file defines
that flag. A reviewer shown "B: the new test does not fail without the fix"
would have been told something true and useful.

### A and A2: which tests failed

37 PRs had at least one test fail under treatment.

- In 25 the failing tests were all added by the PR.
- In 9 they were all tests that already existed. These are mostly snapshot
  tests whose expected output the PR edited in place, plus existing tests
  that gained assertions.
- In 3 it was a mix.

So the check has to compare every test in scope, not only the tests the PR
adds.

9 of the 37 failed only by crashing. In all nine the pre-fix code traps,
crashes or recurses without bound, and the test simply calls it. A policy of "only assertion failures count", proposed in one of the
prior-art issues, would discard a quarter of the proven fixes here. The tool
should report the two kinds separately and let policy decide.

Every failure was confirmed by a second run. None was flaky.

### C: always the same cause

In all 16, the compile errors are in test files that refer to a declaration
the PR added or changed: `extra argument 'helpBanner' in call`, `cannot find
'UniqueSubcommandNamesValidator' in scope`, `type 'LogLevel' does not conform
to protocol 'ExpressibleByArgument'`.

- 7 are features.
- 3 are test-framework migrations whose tests use new test helpers.
- 6 are fixes: a fix that adds an option (swift-markdown #237, and #249 which
  lands the same change again), a fix that restores an API (#908), a fix for a
  compile-time ambiguity (#841), a fix that renames an argument label
  (swift-collections #856), and one whose test code no longer satisfies a
  protocol against the old source (#801).

Retry at finer grain, as the plan asked:

- 12 of the 16 had more than one Swift source file or more than one test file,
  so there was something narrower to try.
- In 8 of those 12, at least one narrower variant built.
- In 3 of those 8, a variant that built also had a test fail on an assertion:
  swift-argument-parser #942 and #855 (both features; reverting one source
  file out of several), and #801 (a fix; keeping one snapshot file).

Reverting a whole file is a blunt tool. Reverting one hunk, or only the hunks
inside existing function bodies, was not tried.

### D: three

- swift-argument-parser #983: the merge commit changes no files. The same
  change had already landed as #970.
- swift-collections #835 and #836: with all traits on, the test target does
  not build on macOS at the base or merge commit (`'memoizedValue(forKey:_:)'
  is only available in macOS 27.0 or newer`). Upstream runs its trait jobs on
  Linux only. With `UnstableHashedContainers` off the controls build, but the
  PR's tests are behind that trait and are not compiled, so nothing can be
  said.

## Worked examples

### A: swift-collections #888, and how it first came out as B

The fix changes two lines in the body of `_spanwiseZip`:

```
-          (a.isEmpty ? i : self.index(pi, offsetBy: c)),
+          (a.isEmpty ? i : self.index(pi, offsetBy: ca - a.count)),
```

The PR adds a test file with two tests. Final result, under treatment:

```
Container_SpanwiseZip_Tests.swift:40: error: -[ContainersTests.Container_SpanwiseZip_Tests
test_earlyExitWithinSpan] : failed - '3' is not equal to '6'
```

Both new tests fail on assertions. Category A. It took three attempts to get
there:

1. **Default configuration: B, with 0 tests added.** The new test file is
   wrapped in `#if UnstableContainersPreview`, a trait that is off by default.
   The tests were never compiled. The harness printed B, which was wrong: the
   honest answer was "not determinable in this configuration".
2. **Traits on, incremental build: B, with 2 tests added.** The tests ran and
   passed against the reverted source. This was a stale build (next section).
3. **Traits on, every Swift file recompiled: A.**

### A2: swift-markdown #276

The fix replaces a recursive tree conversion with an iterative one, to stop a
stack overflow on deeply nested input. Under treatment two of the six new
tests die:

```
test process exited with unexpected signal code 11
(MarkdownTests.CommonMarkConverterTests/testTrulyDeepNestingStackUnwind)
```

There is no assertion to fail. Surviving the call is the test. Because
`swift test --parallel` runs each XCTest test in its own process, the other
305 tests still ran and reported.

### B: swift-collections #829

The fix moves a "collapse an empty B-tree root" step so that it also runs when
the removed key was in the root. The PR adds one test that removes a root key
and checks the remaining keys. With the fix reverted, that test passes: the
dictionary still returns the right keys even though its tree is malformed.
The malformed tree is only caught by an internal assertion, compiled in with
`-Xswiftc -DCOLLECTIONS_INTERNAL_CHECKS`:

```
SortedCollections/_Node.UnsafeHandle.swift:282: Assertion failed: Node key subscript out of bounds
```

### C: swift-markdown #237

Titled as a formatting fix, it adds a formatter option and the new tests set
that option:

```
MarkupFormatterTests.swift:1642:46: error: extra argument 'adjacentDoxygenCommandsSpacing' in call
```

One source file and one test file changed, so there was no narrower variant.
The PR also edits existing behaviour, which a hunk-level revert might reach.

## Stale builds

This is the finding with the widest consequences.

`_spanwiseZip` in #888 is marked `@_alwaysEmitIntoClient`, so its body is
compiled into each module that calls it, including the test module. The
harness reverted the source file and ran `swift build --build-tests` in a
build folder that had just built the merge commit. The build finished and the
tests passed, as they had with the fix in place. Touching the test file and
building again made them fail. The likely explanation is that the test file
was not recompiled and the test module still held the fixed body. The build
log does not name the files it compiles, so that was not confirmed.

The same thing will happen to a mutation tool that edits a line and rebuilds
incrementally: a mutant in an inlinable function will be reported as survived
when it was never compiled into the tests. swift-collections has such
annotations (`@inlinable`, `@_alwaysEmitIntoClient`, `@_transparent`) in 437
source files. swift-argument-parser and swift-markdown have none.

The harness now touches every Swift file before building the merge-commit
control and every treatment, which forces a full recompile. On
swift-collections with four build jobs that build took 20 to 27 seconds. A
cheaper sound rule (recompile only the modules downstream of the edit) is
left for Phase 1.

Which results this affects:

- swift-collections: all 25 were run with the forced recompile.
- swift-argument-parser (25) and five swift-markdown PRs were run before the
  problem was found, with incremental builds. One of the 30 is a D that built
  nothing. The other 29 are A or C, and those stand: a test that fails, or a
  target that does not compile, cannot be produced by a stale test module in
  a package with no inlinable code.
- The other five swift-markdown PRs, including its one B and its three A2
  results, were rerun with the forced recompile and did not change.
- The `treatment_build` field in `results.jsonl` says which mode each record
  used.

## Time

Wall-clock, one PR, covering two controls, the treatment and a confirming
rerun. Most runs used four build jobs and four test workers. The first 25
records ran with three packages at once on all cores, so their times are
inflated; treat these as rough.

| Package | Median per PR | Longest | Median treatment build | Median treatment test |
|---|---|---|---|---|
| swift-markdown | 34 s | 42 s | 5 s (incremental) | 6 s |
| swift-argument-parser | 59 s | 186 s | 4 s (incremental) | 13 s |
| swift-collections | 123 s | 427 s | 24 s (full recompile) | 14 s |

For reference, a cold build of each package took about 30 seconds on all 12
cores, and a full test run took 3, 7 and 38 seconds. With all traits on, the
swift-collections suite took 94 seconds on four workers.

In CI the merge commit is already built and tested, so the added cost of
fail-before is one more build and one more test run, not three.

## Deviations from the plan

- **Sample.** 60 PRs, not 20, and not only fixes. Kinds were labelled before
  the runs.
- **Manifest.** `Package.swift` is kept at the merge commit under treatment.
  Reverting it could remove a new test target and produce a false B. One PR
  was affected (swift-collections #848).
- **Controls.** A test that fails on a control is rerun once and ignored if it
  then passes. This was added after two timing tests failed while the machine
  was overloaded. No such failure appears in the final records.
- **Confirmation.** Tests that fail under treatment are run a second time.
- **swift-collections configuration.** Run with `--traits
  UnstableHashedContainers,UnstableContainersPreview,UnstableSortedCollections`,
  which is what upstream's all-traits job uses.
- **swift-collections test scope.** Only the test targets the PR touches were
  run, to keep the machine cool. Three PRs that touch the shared test-support
  module ran the full suite. A failing test in an untouched target would have
  been missed, which can only turn an A into a B. The other two packages ran
  their full suites.
- **Finer grain.** Per source file and per test file, at most eight variants
  per PR. Two PRs had more than eight.
- **Categories.** A treatment whose tests hang would have been A2 with kind
  `timeout`. None hung.

## Limits

- Three packages, all libraries, all carefully tested. The plan already notes
  that this flatters test quality. The 86% is evidence that the mechanism
  works, not an estimate for application code.
- Two pairs of PRs are the same change twice (#970 and #983 in
  swift-argument-parser, #237 and #249 in swift-markdown), so the sample has
  58 distinct changes.
- Kinds were labelled by one reader from titles.
- macOS only. Two controls failed for a reason that would not occur on Linux.

## Recommendation

1. **Ship fail-before as a first-class check**, with three outcomes for the
   reviewer: tests fail without the change (list them, assertion and crash
   separately), tests pass without the change, and not determinable (show the
   compile error).
2. **Treat "the PR changed test files but no changed test ran" as not
   determinable**, never as a pass. This is the #888 trap. The engine needs
   the list of build configurations the project's CI uses, read from the base
   branch.
3. **Never judge a result from an incremental build after a source edit**
   until Phase 1 has a rule that is shown to be sound. Start Phase 1 by
   measuring the cheapest sound rebuild, because every mutant pays that cost.
4. **Compare all tests in scope**, not only added tests. A quarter of the
   proven fixes were proven by tests that already existed.
5. **Try hunk-level revert on the 16 C cases.** The plan made this mandatory
   only if C were the majority, and it is not. It is still the most likely
   way to get fail-before to say something about a feature PR: 7 of 9 did not
   build, and the file-level variants recovered 2 of those 7. Over all 16 C
   cases they recovered 3: two by reverting one source file, one by keeping
   one snapshot fixture.

## Reproducing

```sh
mkdir -p .work/repos && cd .work/repos
git clone https://github.com/apple/swift-argument-parser.git
git clone https://github.com/apple/swift-collections.git
git clone https://github.com/swiftlang/swift-markdown.git
cd ../..
python3 experiments/phase0/harness.py run --repo swiftlang/swift-markdown
python3 experiments/phase0/harness.py run --repo apple/swift-argument-parser
python3 experiments/phase0/harness.py run --repo apple/swift-collections
python3 experiments/phase0/harness.py collect
python3 experiments/phase0/harness.py report
```

`harness.py candidates` regenerates `sample.json` from the rule and resets the
kind labels, so run it only to build a new sample. The sample was taken when
the default branches were at `56a2bc5f22` (swift-argument-parser),
`1fafba0208` (swift-collections) and `ea1d88be47` (swift-markdown).

Set `TELLTALE_JOBS` to change the number of build jobs and test workers
(default 4).

Files:

- `sample.json`: the 60 PRs and their kinds.
- `results.jsonl`: one record per PR.
- `harness.py`: the throwaway harness.
