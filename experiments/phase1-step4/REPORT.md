# Phase 1, step 4: telling the two kinds of survivor apart

Run on 2026-12-09. Swift 6.4.2 (Xcode 27.2), macOS 27.2.1, arm64, four build
jobs. SwiftMutator as in steps 2 and 3. What this step had to show was fixed
in `ACCEPTANCE.md` before the code was written.

## Result

**C1 to C4, C6 and C7 pass, and half of C5 was wrong**, with the wrapper
as it stands after a review. Three things have to be said with that:

- On the first run C4 failed. See "What failed first".
- The wrapper that first passed everything could call a mutant "not
  reached" that ran and changed what the tests saw. A review showed it. See
  "What the review found".
- **C5's second half was a wrong rule.** `ACCEPTANCE.md` says a file's
  coverage is not used if a mutant whose block was not entered has a line
  that ran. That is no contradiction: in `if n == 0 { return false }` the
  condition runs and the block need not. The rule would have thrown away
  good coverage. It is taken out, and a unit test holds the opposite.

| Expectation | Result | Evidence |
|---|---|---|
| C1. The early-return package | pass | 20 mutants. The 6 below a return that every test takes are "not reached", with coverage saying their line did not run. Step 3's wrapper called the same 6 "survived" |
| C2. Step 2's fixture | pass | The 17 verdicts of step 3 stand; coverage agrees with every one |
| C3. swift-collections #888 | pass | 4 killed, each on a line coverage says ran |
| C4. swift-collections #885 | pass | 15 killed, each on a line coverage says ran. The 12 survivors: all on lines that ran |
| C5. A file whose coverage contradicts its mutants is not used | half | A killed mutant on a line that did not run: unit tests. The other half was wrong, as above |
| C6. No coverage, no change | pass | A run with `--disable-code-coverage` gives each of 20 mutants what step 3's wrapper gives, with `ranInBaseline` absent and the reason coverage was not read. Unit tests for an unreadable file |
| Added after review | pass | A line that starts in code that did not run and goes on with code that did: its 3 mutants are survived, on a line that ran |
| C7. Step 3's expectations | pass | Lines, the baseline check, five refusals, the outputs |

`acceptance.json` holds the evidence and `outputs/` the wrapper's JSON for
nine cases.

## What changed in the wrapper

The wrapper's own run of the unchanged project now has
`--enable-code-coverage`. When the tool's run is done, the wrapper reads how
often each line ran in that first run, and each mutant gets `ranInBaseline`:
true, false, or nothing.

**A mutant that would have been "survived" is "not reached" if no code on
its line ran.** Nothing else changes a verdict.

Three things about how:

- **A line is read stretch by stretch.** The coverage data gives the points
  where the count changes. They cut a line into stretches, each with a
  count or with none. The line ran if any stretch that holds code ran. It
  did not run if every stretch that holds code has a count, and it is 0. If
  a stretch with code has no count, nothing is said of the line. The count
  `llvm-cov` shows beside a line is not used: see "What the review found".
- **A whole line is the unit, and "ran" means some of it did.** Coverage
  also counts the two arms of `a ? b : c`, and the tool's column for a
  mutant is not always where its code starts. So a mutant is called "not
  reached" only when nothing on its line ran, and a mutant in the arm that
  did not run stays "survived".
- **Coverage is checked against the mutants before it is used**, file by
  file. A mutant a test killed ran, so its line has to have run. If a
  file's coverage says a killed mutant's line did not, that file's coverage
  is not used, the report names the file and the line, and its survivors
  stay "survived".

With no coverage, nothing changes. If it cannot be read, the report says so
and why, and every verdict is what step 3 gives. The user's own
`--disable-code-coverage` is one way to get that.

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

**swift-collections #885.** All 12 survivors are on lines of which some
code ran. That is what is recorded. It makes "no test got this far"
unlikely for them, and it does not show that each altered comparison was
itself evaluated: a line that ran is not a change that ran. Step 2 already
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

## What the review found

A review by Codex (GPT 6.2 Sol, high effort, in a checkout of its own) of
the version that passed everything.

1. **A line that ran was counted as not run.** The wrapper took the count
   `llvm-cov` shows beside a line. That count is the count of the region
   the line starts in, or of a region that starts on the line. For a line
   that starts inside a region that did not run, and goes on after the
   region ends with code that did, it is 0:

   ```swift
   _ = left && (
     seed() == 0
   ); return n + 45
   ```

   With `left` false the right side never runs, and the last line starts
   inside it. `return n + 45` runs every time. The reviewer made five such
   cases, among them `}; v += 51` after an `if` that was not taken and a
   call whose closure argument was never called. In each, a mutant changed
   what the test printed and the wrapper called it "not reached". The
   file's killed mutants agreed with the coverage, so the check did not
   catch it. The same shape is common in ordinary Swift: `}.count + offset`
   after a closure that is not called.

   The wrapper now reads a line stretch by stretch, as described above. A
   package with the first of the reviewer's cases is in the acceptance runs.
2. **Coverage is of another build and another run.** A build with coverage
   sets `LLVM_PROFILE_FILE`, and the reviewer wrote code that takes another
   path when it is set. Both baselines ran the same tests with the same
   outcomes, and the wrapper called two mutants "not reached" that ran in
   the tool's runs. Nothing in the wrapper can see this. It is a limit.
3. **The second half of C5.** See "Result".
4. **A file's coverage can be right for its killed mutants and wrong for a
   survivor.** Finding 1 was that. The check stays, as the one thing that
   ties coverage to something known, and the report no longer calls it more.
5. **The user's `--disable-code-coverage` was overridden.** It now stands.
6. **Lost coverage, not wrong verdicts**: a test product that is not an
   `.xctest` bundle is not found; `llvm-cov` is taken from `xcrun` and not
   from the toolchain of the `swift` in use; an export with no file in it
   was read as coverage. The last is mended.
7. **The checker.** C1 passed with the old run's mutants changed or its
   commit another, and C4 with another commit or filter. Both are now
   checked. C6 rested on a helper called with nothing; it now rests on a
   run.
8. **The report said more than was measured** about #885. See above.

## Time

| Case | Step 3 | Now |
|---|---|---|
| Early-return package | 21 s | 23 s |
| Fixture | 51 s | 52 s |
| #888 | 89 s | 91 s |
| #885 | 366 s | 371 s |

Coverage comes from a run the wrapper made anyway, so it costs the export
and no build.

## Limits

- **A line that ran is not a change that ran.** On a line where part ran,
  such as one arm of `a ? b : c`, a mutant in the other part is still
  "survived". `ranInBaseline: true` says some code on the line ran.
- **Coverage is of another build and another run than the mutants'.** Code
  that behaves differently when coverage is gathered, or from one run to
  the next, can be called "not reached" when it ran. The baseline check
  compares tests and outcomes, not paths.
- **Code with no count of its own gets no answer or the wrong one.** The
  initial value of a global or static `let` and a default argument have no
  region in the coverage data. On a line of their own they are not in the
  data, and nothing changes. A one-line function gets no answer either,
  because its signature has no count.
- **The check of coverage against mutants is narrow.** It catches a killed
  mutant on a line that did not run. A file can pass it and be wrong
  elsewhere, as the review showed.
- **Debug builds, one toolchain, macOS.** That coverage maps
  client-emitted bodies was seen in one small package and one real one.
- **The export names every `.xctest` the build left**, with the `llvm-cov`
  that `xcrun` finds. A package whose tests are not in such bundles gets no
  coverage, and so no change.
- **If `swift test` fails only because of coverage**, the unchanged project
  counts as failing and nothing is judged. `--disable-code-coverage` gets
  round that.
- The limits of step 3 stand, but for the one this step is about.

## Reproducing

```sh
swift build -j 4
git worktree add .work/step4/old 5925100 && (cd .work/step4/old && swift build -j 4)
python3 experiments/phase1-step4/accept.py run unit early early-step3 resumed no-coverage fixture 888 885
python3 experiments/phase1-step4/accept.py run failing unblamable other-baseline scratch-path existing-out
python3 experiments/phase1-step4/accept.py check
```

The second line builds step 3's wrapper, for the comparison in C1. The rest
needs what step 3 needs. About ten minutes.
