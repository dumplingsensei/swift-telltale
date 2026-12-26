# Receipt for `2bcee2953`, against `a4c38538a`

**No test noticed 5 of the 22 small changes listed, on 3 of the 25 changed lines counted in Swift source files:**

- `Sources/XCSiftCore/OutputParser.swift:492` `for (name, duration) in lineParser.swiftTestingFunctionPassDurations where duration > thr…`
  - `>` to `>=`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/OutputParser.swift:495` `} else if let index = slow.firstIndex(where: { $0.test == name }), duration > slow[index]…`
  - `>` to `>=`: no test fails; with nothing changed, code on this line ran
  - `>` to `!=`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/OutputParser.swift:501` `return slow.sorted { $0.duration != $1.duration ? $0.duration > $1.duration : $0.test < $…`
  - `>` to `>=`: no test fails; with nothing changed, code on this line ran
  - `<` to `<=`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.

No test arguments were given.

## Without the change

**Tests fail without the change.** With the change, 708 of 708 tests pass. Without it, of those 708 by name:

- 4 fail:
  - `-[XCSiftCoreTests.ParsingTests testSlowSwiftTestingFunctionNameKeepsTheLongerDurationOverAFailure]`
  - `-[XCSiftCoreTests.ParsingTests testSlowSwiftTestingFunctionNameSharedAcrossSuites]`
  - `-[XCSiftCoreTests.ParsingTests testSlowSwiftTestingTestsWithoutDisplayName]`
  - `-[XCSiftCoreTests.ParsingTests testSlowTestsOfEqualDurationAreSortedByName]`
- 0 are in no report of the tests, which shows nothing either way

Files of the change undone for this: 2 of 4. They were undone together, so this is of the change as a whole, and not of each file or line. Kept: 1 of
4 as tests, and 1 of 4 as no target's: `CLAUDE.md`. A file that is no target's is not undone, since what it is for is not known. If the code reads it,
that part of the change was not tried.

## With a small change on each changed line

25 changed lines are in Swift files of library, executable and macro targets: 9 of 25 are blank or start with `//`; 8 of 25 are other lines with no
small change listed, which says nothing about their tests; 8 of 25 have small changes listed, 22 in all. Not counted: 87 lines in test files.

| Of those 8 of 25 lines | Lines |
|---|---|
| a test caught every change listed for the line | 5 of 8 |
| no test noticed some change on the line | 3 of 8 |
| neither, and some change is not determinable | 0 of 8 |

| Of the changes listed, 22 in all | Changes |
|---|---|
| a test caught it | 17 of 22 |
| no test noticed it | 5 of 22 |
| not determinable | 0 of 22 |

12 of the 34 changes tried were on lines that did not change, and are not among the 22 of 34 counted here.
