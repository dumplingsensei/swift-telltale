# Receipt for `a4c38538a`, against `a905c959c`

**No test noticed 2 of the 6 small changes listed, on 2 of the 4 changed lines counted in Swift source files:**

- `Sources/XCSiftCore/LineParser.swift:1749` `lastParen.upperBound <= secondsEnd.lowerBound`
  - `<=` to `<`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/LineParser.swift:2060` `lastParen.upperBound <= secondsEnd.lowerBound`
  - `<=` to `<`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.

No test arguments were given.

## Without the change

**Tests fail without the change.** With the change, 704 of 704 tests pass. Without it, of those 704 by name:

- 2 fail:
  - `-[XCSiftCoreTests.LineParserTests testFailedTestWithLogGluedToTheDuration]`
  - `-[XCSiftCoreTests.LineParserTests testPassedTestWithLogGluedToTheDuration]`
- 0 are in no report of the tests, which shows nothing either way

Files of the change undone for this: 1 of 2. That file was undone as a whole, so this is not of each line. The other is a test, and was kept.

## With a small change on each changed line

4 changed lines are in Swift files of library, executable and macro targets: 0 of 4 are blank or start with `//`; 2 of 4 are other lines with no small
change listed, which says nothing about their tests; 2 of 4 have small changes listed, 6 in all. Not counted: 18 lines in test files.

| Of those 2 of 4 lines | Lines |
|---|---|
| a test caught every change listed for the line | 0 of 2 |
| no test noticed some change on the line | 2 of 2 |
| neither, and some change is not determinable | 0 of 2 |

| Of the changes listed, 6 in all | Changes |
|---|---|
| a test caught it | 4 of 6 |
| no test noticed it | 2 of 6 |
| not determinable | 0 of 6 |
