# Receipt for `a2c7430e3`, against `a70e781b4`

**No test noticed 10 of the 47 small changes listed, on 7 of the 146 changed lines counted in Swift source files:**

- `Sources/XCSiftCore/LineParser.swift:1349` `file: failure.file ?? location.file,`
  - `failure.file ?? location.file` to `location.file`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/LineParser.swift:1350` `line: failure.line ?? location.line,`
  - `failure.line ?? location.line` to `location.line`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/LineParser.swift:1433` `guard count > 0 else { return nil }`
  - `>` to `>=`: no test fails; with nothing changed, code on this line ran
  - `>` to `!=`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/LineParser.swift:1435` `guard body.last == " " else { return nil }`
  - `body.last == " "` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/LineParser.swift:1931` `let components = beforeError.split(separator: ":", omittingEmptySubsequences: false)`
  - `false` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/LineParser.swift:1932` `if components.count >= 2, let lineNum = Int(components[components.count - 1]) {`
  - `components.count >= 2` to `true`: no test fails; with nothing changed, code on this line ran
  - `>=` to `==`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/LineParser.swift:2167` `if words.count >= 2, let skipped = Int(words[words.count - 2]), let executed = executedCo…`
  - `words.count >= 2` to `true`: no test fails; with nothing changed, code on this line ran
  - `>=` to `==`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.

No test arguments were given.

## Without the change

**Tests fail without the change.** With the change, 699 of 699 tests pass. Without it, of those 699 by name:

- 11 fail:
  - `-[XCSiftCoreTests.ParsingTests testEveryXCTestFailureIsAFailedTest]`
  - `-[XCSiftCoreTests.ParsingTests testExpectedFailureLeavesRealFailuresReported]`
  - `-[XCSiftCoreTests.ParsingTests testIndentedXCTFailIsAFailedTest]`
  - `-[XCSiftCoreTests.ParsingTests testSkippedXCTestIsNotPassed]`
  - `-[XCSiftCoreTests.ParsingTests testSkippedXCTestsInAMixedRun]`
  - and 6 more of these 11
- 0 are in no report of the tests, which shows nothing either way

Files of the change undone for this: 4 of 7. They were undone together, so this is of the change as a whole, and not of each file or line. Kept: 2 of
7 as tests, and 1 of 7 as no target's: `CLAUDE.md`. A file that is no target's is not undone, since what it is for is not known. If the code reads it,
that part of the change was not tried.

## With a small change on each changed line

146 changed lines are in Swift files of library, executable and macro targets: 35 of 146 are blank or start with `//`; 76 of 146 are other lines with
no small change listed, which says nothing about their tests; 35 of 146 have small changes listed, 47 in all. Not counted: 245 lines in test files.

| Of those 35 of 146 lines | Lines |
|---|---|
| a test caught every change listed for the line | 28 of 35 |
| no test noticed some change on the line | 7 of 35 |
| neither, and some change is not determinable | 0 of 35 |

| Of the changes listed, 47 in all | Changes |
|---|---|
| a test caught it | 37 of 47 |
| no test noticed it | 10 of 47 |
| not determinable | 0 of 47 |

27 of the 74 changes tried were on lines that did not change, and are not among the 47 of 74 counted here.
