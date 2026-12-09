# Phase 1, step 9: a changed file that is no target's is kept

Written on 2026-12-09, before the code. If an expectation below turns out
to be wrong, the report says so. It is not changed here after the fact.

## Why

Fail-before undoes every file a change touches but the files of test
targets and the manifests. A file that belongs to no target was undone
with the rest: a README, a script, and also a fixture that a test reads
from outside its target's folder. A review of step 8 changed only such a
fixture. The test that reads it failed without the change and was
reported as noticing the change, which says nothing of the code.

The owner decided (decision 20 in `PLAN.md`): a changed file that is no
target's is kept as the change has it, and the output says which files
those are. What such a file is for is not known, and that is put before
the reader and not decided for them.

## What is to be built

- **Whose a file is.** A target's source or resource is that target's.
  Any other file is the target's whose folder it is in, as before. A file
  that is neither is no target's.
- **A changed file that is no target's is kept**, and is in the output's
  list of kept files as `noTarget`, beside `test` and `manifest`.
- **A package with a test target at its root.** There a file that is
  nobody's could be that target's fixture, and the tool gave
  `notDeterminable` for a change that touched one. Such a file is now no
  target's like any other, and kept.
- **The receipt** names the kept files that are no target's and says that
  they were not undone. Its summary no longer says that all kept files are
  tests and manifests.
- **The schemas** become `telltale.failBefore/2` and `telltale.receipt/2`:
  a kept file can be of a new kind, and the receipt has a new field.

Everything else is as step 8 left it.

## Expectations

Each is pass, fail or unknown. Unknown counts as not passed. The made
cases are on the package of steps 6 to 8.

**F1. The four pull requests give what they gave**: the results,
witnesses and counts of X1 to X4 of step 6. Whether one of them touches a
file of no target is not known beforehand. The report says for each.

**F2. A fixture outside the test target's folder.** A test reads
`Fixtures/expected.txt` at the package's root. The change corrects that
file and adds a function no test calls: `noTestNotices`. The file is in
the list of kept files as `noTarget`, and not among the files undone. The
tool as step 8 left it gives `testsNotice` for that commit, with that
test: the report shows it.

**F3. A change of such a file alone**: `notDeterminable`, since nothing is
undone, and the file is in the list of kept files.

**F4. A package with a test target at its root**, where the change
touches a file that is nobody's and a source of the library: a result
that is not `notDeterminable` for that file, with the file kept as
`noTarget`. A unit test of whose a file is.

**F5. The receipt says what was kept.** A receipt made of F2's output
names `Fixtures/expected.txt` in its summary as kept and no target's, and
has it in `receipt.json`. A receipt of an output with no such file says
nothing of files that are no target's. A receipt of an output of
`telltale.failBefore/1` is refused.

**F6. Step 8's cases give their results**: L2 to L6 of step 8 and the
three cases added after its reviews, but for the part of L2 that is of
step 7's tool.

**F7. What is undone is what is said. Nothing private in the outputs.**

**F8. The other check still holds**: `telltale mutants` gives what step 4
recorded for its two packages.

**F9. The receipt's checks**: W1, W2, W3 and W5 of step 2 of Phase 2 pass
on receipts made with this step's outputs.

**F10. The unit tests pass.**

## What decides

All pass: a fixture kept outside the tests' folder no longer makes a
witness of the test that reads it.

F1 differs in a result: stop. That has to be settled by hand first.

Anything else fails: fix and run again, and say in the report what failed
first.

## Known beforehand, and not covered

- **A file of no target that the code reads** is kept too: a
  configuration read when the code runs, an input of a build plugin. That
  part of the change is then not tried, and `noTestNotices` says nothing
  of it. The output and the receipt name the file. That is the price of
  the decision, and why the file is named.
- **A file in a target's folder that is not its source or resource** is
  still that target's, and undone if the target is no test target.
- **A fixture in the folder of a target that is no test target** is
  undone, as before.
