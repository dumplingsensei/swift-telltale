# Phase 1, step 4: telling the two kinds of survivor apart

Written on 2026-12-09, before the code. If an expectation below turns out to
be wrong, the report says so. It is not changed here after the fact.

## The problem

Step 3 found that SwiftMutator's record of running is of the block a
mutant's switch wraps, often a whole function body. So "survived" holds two
things a reviewer wants apart: a test ran the changed code and did not mind,
and no test got as far as it (a mutant below a return that every test
takes). Line coverage of the unchanged project's test run can tell them
apart, if it is right.

## What is to be built

The wrapper's own run of the unchanged project gets `--enable-code-coverage`.
From the coverage file `swift test` writes, the wrapper reads how often each
line ran, as `llvm-cov` counts a line. Each mutant gets `ranInBaseline`:
true, false, or nothing if the line is not in the coverage data.

A mutant that would have been "survived" is "not reached" if its line ran
zero times. Nothing else changes a verdict.

The coverage data is checked against what the mutants themselves show,
file by file. If a killed mutant's line ran zero times, or a mutant whose
block was not entered has a line that ran, the coverage of that file is not
used, and its survivors stay "survived" with `ranInBaseline` empty.

A whole line is the unit, on purpose. Coverage also counts parts of a line,
such as the branches of `a ? b : c`, and the tool's column for a mutant is
not always where its code starts. A mutant is called "not reached" by
coverage only when no part of its line ran.

## What was already seen, by hand

One probe, on a package of six functions with four tests, with
`swift test --enable-code-coverage`: for a plain function, an `@inlinable`
one and an `@_alwaysEmitIntoClient` one, each with
`if value == 0 { return 42 }` above `return value + 1` and each called only
with 0, the coverage file gives the second line a count of 0 and the first a
count of 1. Two functions no test calls have count 0. The tool was not run
on that package.

So that coverage sees client-emitted bodies in a small package is known.
What the wrapper reports for it, and whether coverage is right on
swift-collections, is not.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed.

**C1. The early-return package** (the probe's package, made by the
acceptance script with one commit `base` and one commit `change` that adds
all of its code). Whatever mutants the tool makes:

- every mutant on `return value + 1` in `plainEarly`, `clientEarly` and
  `inlinableEarly` is "not reached", with `ranInBaseline` false;
- every mutant on the three `if value == 0 { return 42 }` lines and on
  `a + b` is killed or survived, with `ranInBaseline` true;
- every mutant in `unreached` and `clientUnreached` is "not reached", with
  `ranInBaseline` false;
- there is at least one mutant in each of the three groups, and with the
  wrapper of step 3 (commit `5925100`) the first group is "survived".

**C2. Step 2's fixture.** The 17 verdicts of step 3 stand. The 7 killed and
3 survived have `ranInBaseline` true, the 2 not reached have it false.

**C3. swift-collections #888.** 4 killed, as before, each with
`ranInBaseline` true. This is the check that coverage is right for an
`@_alwaysEmitIntoClient` body in a real package: these mutants are known to
run.

**C4. swift-collections #885.** 15 killed, each with `ranInBaseline` true.
The other 12 were "survived" in step 3. What coverage says of them is not
predicted: it is the measurement. Each is reported as survived with true, or
not reached with false, and the report lists which.

**C5. A file whose coverage contradicts its mutants is not used.** Shown by
unit tests on made input: a killed mutant on a line with count 0, and a
mutant whose block was not entered on a line with a count above 0. In both,
every mutant of that file has `ranInBaseline` empty and a survivor stays
"survived".

**C6. No coverage, no change.** With the coverage file missing or
unreadable, every verdict is what step 3 gives, `ranInBaseline` is empty,
and the report says coverage was not read.

**C7. Step 3's expectations still hold**: the refusals, the baseline check,
the counts, and nothing of this machine in the outputs.

## What decides

All pass: the wrapper reports the two kinds of survivor apart, and step 5
(fail-before in the tool) starts.

C3 fails, or a killed mutant in C4 has `ranInBaseline` false: coverage is
not right for this code. Stop, say which lines, and do not use coverage to
change a verdict until that is understood.

Anything else fails: fix the wrapper and run again, and say in the report
what failed first.
