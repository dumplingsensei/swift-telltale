# Receipt for `123456789`, against `fedcba098`

**No test noticed 2 of the 9 small changes listed, on 2 of the 19 changed lines counted in Swift source files:**

- `Sources/Lib/Lib.swift:5` `a.value < b.value`
  - `<` to `<=`: no test fails; with nothing changed, code on this line ran
  - `a.value < b.value` to `true`: not determinable: `its test run was stopped at the time limit of 20 s`
- `Sources/Lib/Lib.swift:18` `x * 2`
  - `*` to `/`: no test enters the block this is in
  - `x * 2` to `0`: not determinable: `a test run failed, but the changed code is not recorded as having run`

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does. 3 of the 9 are not determinable.

No test arguments were given.

## Without the change

**Tests fail without the change.** With the change, 4 of 4 tests pass. Without it, of those 4 by name:

- 2 fail:
  - `-[LibTests.LibTests testLower]`
  - `-[LibTests.LibTests testTotal]`
- 0 are in no report of the tests, which shows nothing either way

Files of the change undone for this: 1 of 2. What changed in it was undone together, so this is of the change as a whole, and not of each line. The
other is a test, and was kept.

## With a small change on each changed line

19 lines were added or changed in Swift files of library, executable and macro targets: 3 of 19 are blank or start with `//`; 12 of 19 are other lines
with no small change listed, which says nothing about their tests; 4 of 19 have small changes listed, 9 in all, to see whether a test fails. Not
counted: 6 changed lines in test files.

| Of those 4 of 19 lines | Lines |
|---|---|
| a test caught every change listed for the line | 1 of 4 |
| no test noticed some change on the line | 2 of 4 |
| neither, and some change is not determinable | 1 of 4 |

| Of the changes listed, 9 in all | Changes |
|---|---|
| a test caught it | 4 of 9 |
| no test noticed it | 2 of 9 |
| not determinable | 3 of 9 |

**Not determinable on 1 of 4 lines:**

- `Sources/Lib/Lib.swift:10` `a < b ? a : b`
  - `<` to `<=`: not determinable: `the tool reports a build error for it`
