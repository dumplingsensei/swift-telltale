# Receipt for `a70e781b4`, against `5e8da86c1`

**No test noticed 5 of the 34 small changes listed, on 3 of the 101 changed lines counted in Swift source files:**

- `Sources/XCSiftCore/LineParser.swift:732` `firstByte == 0x5B || firstByte == 0xE2 || firstByte == 0x3A`
  - `firstByte == 0x5B` to `true`: no test fails; with nothing changed, code on this line ran
  - `firstByte == 0xE2` to `true`: no test fails; with nothing changed, code on this line ran
  - `firstByte == 0x3A` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/LineParser.swift:985` `withoutIndentation(Substring(line)).hasPrefix(XcodebuildSymbols.expectFailureLogPrefix)`
  - `withoutIndentation(Substring(line)).hasPrefix(XcodebuildSym…` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/LineParser.swift:1328` `guard command.first == " " || command.hasPrefix(XCBeautifySymbols.workflowMessageSeparato…`
  - `command.first == " "` to `true`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.

No test arguments were given.

## Without the change

**Tests fail without the change.** With the change, 687 of 687 tests pass. Without it, of those 687 by name:

- 15 fail:
  - `-[XCSiftCoreTests.ParsingTests testExpectedFailureIsNotAFailure]`
  - `-[XCSiftCoreTests.ParsingTests testExpectedFailureLeavesRealFailuresReported]`
  - `-[XCSiftCoreTests.ParsingTests testExpectedFailuresOfEveryAssertionKind]`
  - `-[XCSiftCoreTests.ParsingTests testIndentedExpectedFailureIsNotAFailure]`
  - `-[XCSiftCoreTests.XcbeautifyGitHubActionsTests testFailingTestMessageIsTrimmed]`
  - and 10 more of these 15
- 0 are in no report of the tests, which shows nothing either way

Files of the change undone for this: 4 of 8. They were undone together, so this is of the change as a whole, and not of each file or line. Kept: 3 of
8 as tests, and 1 of 8 as no target's: `CLAUDE.md`. A file that is no target's is not undone, since what it is for is not known. If the code reads it,
that part of the change was not tried.

## With a small change on each changed line

101 changed lines are in Swift files of library, executable and macro targets: 32 of 101 are blank or start with `//`; 48 of 101 are other lines with
no small change listed, which says nothing about their tests; 21 of 101 have small changes listed, 34 in all. Not counted: 296 lines in test files.

| Of those 21 of 101 lines | Lines |
|---|---|
| a test caught every change listed for the line | 18 of 21 |
| no test noticed some change on the line | 3 of 21 |
| neither, and some change is not determinable | 0 of 21 |

| Of the changes listed, 34 in all | Changes |
|---|---|
| a test caught it | 29 of 34 |
| no test noticed it | 5 of 34 |
| not determinable | 0 of 34 |

25 of the 59 changes tried were on lines that did not change, and are not among the 34 of 59 counted here.
