# Phase 1, step 8: the tests of a touched test target, from `swift test list`

Written on 2026-12-09, before the code. If an expectation below turns out
to be wrong, the report says so. It is not changed here after the fact.

## Why

A change to tests that did not run is never "no test notices". So where a
change touches a test file, fail-before holds every test that file defines
to have passed with the change. Which tests those are, it read from the
file's text. Three reviews each found a legal declaration that reading
missed: `func` and the name on two lines, a name in backticks, a comment
between the two, a name with a character that is no letter, a name given
with `@objc`. Each time a filter that left the missed test out gave "no
test notices". And a file of Swift Testing tests was not read at all: a
change that touched one could never give "no test notices".

The owner decided to stop reading the text (decision 19 in `PLAN.md`).

## What was looked at first

A throwaway package and a built clone of swift-collections, on Swift 6.4.2.

1. `swift test list --skip-build` prints one line for each test: an XCTest
   test as `Module.Class/method`, a Swift Testing test as
   `Module.Suite/function(labels:)`, with `/` between nested suites, and
   `Module.function()` for one in no suite.
2. It lists every test of every test target. `--filter` and `--skip` do
   not narrow it.
3. On the clone of swift-collections built for #825, with its package
   traits, it takes about 2 s and lists 1158 tests, 36 of them of
   `HeapTests`, which is how many that run's report has.
4. An `XCTestCase` class nested in another type is listed, as
   `Module.Outer.Inner/method`. `swift test --parallel` does not run it and
   reports it as passed.

## What is to be built

After the run with the change, and only if the change touches a file of a
test target, fail-before asks `swift test list --skip-build` in that
clone, with the user's arguments but for `--filter` and `--skip`.

For each test target the change touches a file of: every test the list
has for that target has to be among the tests that passed with the
change, as often as it is listed. If not, the result is not
`noTestNotices` but `notDeterminable`, and the reason names the target,
how many of its tests did not pass, and the first of them. The same if the
list cannot be had, or has no test of that target.

This is by target, not by file: the list does not say which file a test
is in. A filter that leaves out part of a touched test target, and a test
of that target that skips itself, now stop `noTestNotices` wherever in
the target they are.

The reading of a test file's text is taken out, with the rule that a
touched file of Swift Testing tests is never judged.

A test's name in the list is matched to its name in the report: an XCTest
test `Module.Class/method` is `-[Module.Class method]`, and a Swift Testing
test is the same in both but for `/` and `.` between its parts.

Nothing else changes: not the witnesses, not the comparison of the two
runs, not the output's schema.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed. The cases are
on step 7's made package unless said.

**L1. The four pull requests give what they gave**: X1 to X4 of step 6.
For #825 the change touches a test file, and the result is still
`noTestNotices` with 36 tests.

**L2. A touched file of Swift Testing tests can be judged.** The change
adds a Swift Testing test to a test file and no test notices the change:
`noTestNotices`. Step 7's tool gives `notDeterminable` for that commit,
which the report shows with the reason it gave.

**L3. A Swift Testing test that a filter leaves out.** The same change,
with a filter that runs only part of that test target: `notDeterminable`,
and the reason names the target and a test that was left out.

**L4. Declarations the reading of text missed.** The change touches an
XCTest file that declares tests in the five ways named under "Why", and a
filter leaves those five out: `notDeterminable`, the reason gives five
tests as not passed, and the list has each of the five.

**L5. A test case class nested in a type**, in a test file the change
touches: `notDeterminable`, and the reason names that test. (Rests on 4.)

**L6. Step 7's made cases give their results.** X5b, X5d, X6, X7, Y2, and
the case added after step 7 of a test in the code under test, as step 7
had them. X8 (a test that skips itself), Y3 (a declaration over two
lines), and of X9 the touched test target that a filter leaves out and the
touched file with one test left out: `notDeterminable` as before, with the
reason in its new form, naming the target and the test. The rest of X9 as
before.

**L7. What is undone is what is said. Nothing private in the outputs.**

**L8. The other check still holds**: `telltale mutants` gives what step 4
recorded for its two packages.

**L9. The receipt's checks**: W1, W2, W3 and W5 of step 2 of Phase 2 pass
on receipts made with this step's outputs. W4 is not asked for: it holds a
receipt of a package that is made anew, as step 7 found.

**L10. The unit tests pass.**

## What decides

All pass: which tests a touched test target has is no longer read from
text, and that limit is closed.

L1 differs in a result: stop. That has to be settled by hand first.

Anything else fails: fix and run again, and say in the report what failed
first.

## Known beforehand, and not covered

- **By target is coarser than by file.** A package that runs a part of a
  test target the change touches gets `notDeterminable` where the test it
  left out is in another file of that target. So does one with a test in
  that target that skips itself.
- **The list is `swift test`'s own, and is trusted.** A test it does not
  list is not held to have run.
- **Something written to standard output while the tests are listed** can
  read as a test. A line that names no test of the target changes nothing,
  and one that does can only stop `noTestNotices`.
- **Entries of one name** are counted, as elsewhere.
- **An argument that `swift test list` does not take** stops
  `noTestNotices` for a change that touches tests, with the reason.
