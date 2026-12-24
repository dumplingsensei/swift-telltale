# Receipt for `babd11258`, against `30bf5dbe3`

**No test noticed 5 of the 17 small changes listed, on 4 of the 33 changed lines counted in Swift source files:**

- `Sources/Lib/Lib.swift:5` `a.value < b.value`
  - `<` to `<=`: no test fails; with nothing changed, code on this line ran
- `Sources/Lib/Lib.swift:16` `while i < n {`
  - `<` to `!=`: no test fails; with nothing changed, code on this line ran
- `Sources/Lib/Lib.swift:23` `x + 1`
  - `x + 1` to `0`: no test enters the block this is in
  - `+` to `-`: no test enters the block this is in
- `Sources/Lib/Lib.swift:32` `n - 1`
  - `n - 1` to `0`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does. 5 of the 17 are not determinable.

No test arguments were given.

## Without the change

**Not shown this way.** Without the change the tests do not build, so none of them can say anything:

- `Tests/LibSwiftTests/LibSwiftTests.swift:3: cannot find 'total' in scope`

Files of the change undone for this: 1 of 4. The others are tests, and were kept. Lines only removed and files that are not Swift are not judged here,
and not counted below.

## With a small change on each changed line

33 changed lines are in Swift files of library, executable and macro targets: 5 of 33 are blank or start with `//`; 20 of 33 are other lines with no
small change listed, which says nothing about their tests; 8 of 33 have small changes listed, 17 in all. Not counted: 15 lines in test files.

| Of those 8 of 33 lines | Lines |
|---|---|
| a test caught every change listed for the line | 2 of 8 |
| no test noticed some change on the line | 4 of 8 |
| neither, and some change is not determinable | 2 of 8 |

| Of the changes listed, 17 in all | Changes |
|---|---|
| a test caught it | 7 of 17 |
| no test noticed it | 5 of 17 |
| not determinable | 5 of 17 |

**Not determinable on 2 of 8 lines:**

- `Sources/Lib/Lib.swift:11` `a < b ? a : b`
  - `<` to `<=`: not determinable: `the build failed at its code: referencing operator function '<=' on 'Comparable' requires that`
    `'Rank' conform to 'Comparable'`
  - `<` to `!=`: not determinable: `left out with its line: the build failed at another mutant there, or on a line that reads the same`
  - `a < b` to `false`: not determinable: `left out with its line: the build failed at another mutant there, or on a line that reads the same`
  - `a < b ? a : b` to `a < b ? b :  a`: not determinable:
    `left out with its line: the build failed at another mutant there, or on a line that reads the same`
- `Sources/Lib/Lib.swift:17` `i = i + 1`
  - `+` to `-`: not determinable: `its test run was stopped at the time limit of 20 s`
