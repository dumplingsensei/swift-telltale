# Receipt for b4b7a517c, against 3b6d7e140

Tests were run with `swift test`.

## Without the change

Not run.

## With each changed line changed

33 lines were added or changed in source files:

- 5 of 33 are blank or a comment;
- on 20 of 33 nothing was tried, which says nothing about their tests;
- on 8 of 33 a small change was made, to see whether a test fails.

| Of those 8 of 33 lines | Lines | Changes tried |
|---|---|---|
| a test failed for every change | 2 of 8 | 7 of 17 |
| no test noticed a change | 4 of 8 | 5 of 17 |
| not determinable | 2 of 8 | 5 of 17 |

**No test noticed a change on 4 of 8 lines:**

- Sources/Lib/Lib.swift:5 `a.value < b.value`
  - `<` to `<=`: a test runs code on this line, and none fails
- Sources/Lib/Lib.swift:16 `while i < n {`
  - `<` to `!=`: a test runs code on this line, and none fails
- Sources/Lib/Lib.swift:23 `x + 1`
  - `x + 1` to `0`: no test runs the block this is in
  - `+` to `-`: no test runs the block this is in
- Sources/Lib/Lib.swift:32 `n - 1`
  - `n - 1` to `0`: a test runs code on this line, and none fails

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.

**Not determinable on 2 of 8 lines:**

- Sources/Lib/Lib.swift:11 `a < b ? a : b`
  - `<` to `<=`: the build failed at its code: referencing operator function '<=' on 'Comparable' requires that 'Rank' conform to 'Comparable'
  - `<` to `!=`: left out with its line: the build failed at another mutant there, or on a line that reads the same
  - `a < b` to `false`: left out with its line: the build failed at another mutant there, or on a line that reads the same
  - `a < b ? a : b` to `a < b ? b :  a`: left out with its line: the build failed at another mutant there, or on a line that reads the same
- Sources/Lib/Lib.swift:17 `i = i + 1`
  - `+` to `-`: its test run was stopped at the time limit of 20 s

