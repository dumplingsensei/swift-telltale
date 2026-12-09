# Phase 1, step 4: telling the two kinds of survivor apart

Run on 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64, four build
jobs. SwiftMutator as in steps 2 and 3. What this step had to show was fixed
in `ACCEPTANCE.md` before the code was written.

## Result

**C1 to C7 pass**, on the second run. On the first, C4 failed: see "What
failed first".

| Expectation | Result | Evidence |
|---|---|---|
| C1. The early-return package | pass | 20 mutants. The 6 below a return that every test takes are "not reached", with coverage saying their line did not run. Step 3's wrapper called the same 6 "survived" |
| C2. Step 2's fixture | pass | The 17 verdicts of step 3 stand; coverage agrees with every one |
| C3. swift-collections #888 | pass | 4 killed, each on a line coverage says ran |
| C4. swift-collections #885 | pass | 15 killed, each on a line coverage says ran. The 12 survivors: all on lines that ran |
| C5. A file whose coverage contradicts its mutants is not used | pass | Unit tests |
| C6. No coverage, no change | pass | Unit tests |
| C7. Step 3's expectations | pass | Lines, the baseline check, five refusals, the outputs |

`acceptance.json` holds the evidence and `outputs/` the wrapper's JSON for
seven cases.

## What changed in the wrapper

The wrapper's own run of the unchanged project now has
`--enable-code-coverage`. When the tool's run is done, the wrapper reads how
often each line ran in that first run, and each mutant gets `ranInBaseline`:
true, false, or nothing.

**A mutant that would have been "survived" is "not reached" if no part of
its line ran.** Nothing else changes a verdict.

Three things about how:

- **A whole line is the unit.** A line's count is worked out as `llvm-cov`
  works it out for its line view, so 0 means no part of the line ran.
  Coverage also counts parts of a line, such as the two arms of
  `a ? b : c`, and the tool's column for a mutant is not always where its
  code starts. Asking about the whole line cannot call a mutant unrun
  because of where its column fell.
- **Coverage is checked against the mutants before it is used**, file by
  file. A mutant a test killed ran, so its line has to have run. A mutant
  whose block no test entered did not run, so its line must not have. If a
  file's coverage says otherwise for any mutant, that file's coverage is
  not used, the report names the file and the line, and its survivors stay
  "survived".
- **With no coverage, nothing changes.** If the coverage cannot be read,
  the report says so and why, and every verdict is what step 3 gives.

## What the sample shows

**The early-return package.** Three functions, one plain, one `@inlinable`
and one `@_alwaysEmitIntoClient`, each with `if value == 0 { return 42 }`
above `return value + 1`, each called by its test with 0 only. Two more
functions that no test calls.

| Mutants | Step 3's wrapper | Now |
|---|---|---|
| 6 on `return value + 1` | survived | not reached, line did not run |
| 3 `value == 0` to `true` | survived | survived, line ran |
| 7 others on lines that ran | killed | killed |
| 4 in the functions no test calls | not reached | not reached |

The three that still survive are right to: with only 0 ever passed in,
`value == 0` and `true` cannot be told apart by these tests.

**swift-collections #885.** All 12 survivors are on lines that ran. So for
this merged fix the finding is the stronger of the two: tests run the
changed comparisons and do not mind when they are altered. Step 2 already
noted that some of these sit in a guard that may only save work.

**swift-collections #888.** The four mutants are in an
`@_alwaysEmitIntoClient` body, the kind of code step 1 found stale builds
for and the plan was unsure coverage would see. They are known to run,
since tests kill them, and coverage has their lines as run.

## What failed first

On the first run, C4 failed: every mutant of #885 in `BitSet.Counted.swift`
had no `ranInBaseline`. The wrapper read the coverage file that `swift test`
writes, and that file did not hold `BitSet.Counted.swift` at all. It held
279 files, with source files of 5 of the package's modules. `BitCollections`
was not among them, though its tests were the ones that ran.

The file is an export over one test bundle. swift-collections has 13. The
profile data beside it holds them all: an export made by hand with every
bundle named held 698 files, `BitSet.Counted.swift` among them, with counts
on the lines in question.

The wrapper now makes that export itself (`llvm-cov export`, the profile
data, every test bundle the build left). The early-return package and step
2's fixture have one test bundle or small ones and did not show this. #888
did not either, because its module happened to be in the one bundle.

The failure was of the safe kind. With no coverage for a file, the wrapper
left its verdicts as the tool had them.

## Time

| Case | Step 3 | Now |
|---|---|---|
| Early-return package | 21 s | 21 s |
| Fixture | 51 s | 49 s |
| #888 | 89 s | 88 s |
| #885 | 366 s | 366 s |

Coverage comes from a run the wrapper made anyway, so it costs the export
and no build.

## Limits

- **A line that ran is not a change that ran.** On a line where part ran,
  such as one arm of `a ? b : c`, a mutant in the other part is still
  "survived". The whole-line rule errs to that side on purpose.
- **Coverage is of the unchanged project's run**, not of the mutant's. A
  mutant that changes which lines run is still asked about its own line in
  the run without it. For "did any test get here" that is the right run.
- **The check of coverage against mutants is only as wide as the mutants.**
  A file with no killed mutant and none whose block was not entered has
  nothing to be checked against, and its coverage is used as it is.
- **Debug builds, one toolchain, macOS.** That coverage maps
  client-emitted bodies was seen in one small package and one real one.
- **The export names every `.xctest` the build left.** A package whose
  tests are not in such bundles gets no coverage, and so no change.
- The limits of step 3 stand, but for the one this step is about.

## Reproducing

```sh
swift build -j 4
git worktree add .work/step4/old 5925100 && (cd .work/step4/old && swift build -j 4)
python3 experiments/phase1-step4/accept.py run unit early early-step3 fixture 888 885
python3 experiments/phase1-step4/accept.py run failing unblamable other-baseline scratch-path existing-out
python3 experiments/phase1-step4/accept.py check
```

The second line builds step 3's wrapper, for the comparison in C1. The rest
needs what step 3 needs. About ten minutes.
