# Receipt for `5e8da86c1`, against `e917d441b`

**No test noticed 5 of the 25 small changes listed, on 4 of the 72 changed lines counted in Swift source files:**

- `Sources/XCSiftCore/LineParser.swift:876` `swiftTestingFailedTestsInRun.removeAll(keepingCapacity: true)`
  - `true` to `false`: no test fails; with nothing changed, code on this line ran
  - `swiftTestingFailedTestsInRun.removeAll(keepingCapacity: tru…` to `removed line`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/OutputParser.swift:384` `let movedLocation = mergedFile != existing.file || mergedLine != existing.line`
  - `mergedFile != existing.file` to `false`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/OutputParser.swift:390` `if movedLocation || mergedDuration != existing.duration {`
  - `mergedDuration != existing.duration` to `true`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/OutputParser.swift:400` `} else if mergedArguments != existing.arguments {`
  - `mergedArguments != existing.arguments` to `true`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.

No test arguments were given.

## Without the change

**Tests fail without the change.** With the change, 671 of 671 tests pass. Without it, of those 671 by name:

- 8 fail:
  - `-[XCSiftCoreTests.SwiftTestingFailureTests testArgumentCountsNamesAndPlatformSymbols]`
  - `-[XCSiftCoreTests.SwiftTestingFailureTests testExpressionExpansionStaysOutOfTheMessage]`
  - `-[XCSiftCoreTests.SwiftTestingFailureTests testFailedRunSummaryCountsFailedTestsNotIssues]`
  - `-[XCSiftCoreTests.SwiftTestingFailureTests testFailingCaseElsewhereReplacesTheArguments]`
  - `-[XCSiftCoreTests.SwiftTestingFailureTests testFailingCasesAtOnePlaceListTheirArguments]`
  - and 3 more of these 8
- 0 are in no report of the tests, which shows nothing either way

Files of the change undone for this: 4 of 5. They were undone together, so this is of the change as a whole, and not of each file or line. The other
is a test, and was kept.

## With a small change on each changed line

72 changed lines are in Swift files of library, executable and macro targets: 16 of 72 are blank or start with `//`; 43 of 72 are other lines with no
small change listed, which says nothing about their tests; 13 of 72 have small changes listed, 25 in all. Not counted: 121 lines in test files.

| Of those 13 of 72 lines | Lines |
|---|---|
| a test caught every change listed for the line | 9 of 13 |
| no test noticed some change on the line | 4 of 13 |
| neither, and some change is not determinable | 0 of 13 |

| Of the changes listed, 25 in all | Changes |
|---|---|
| a test caught it | 20 of 25 |
| no test noticed it | 5 of 25 |
| not determinable | 0 of 25 |

17 of the 42 changes tried were on lines that did not change, and are not among the 25 of 42 counted here.
