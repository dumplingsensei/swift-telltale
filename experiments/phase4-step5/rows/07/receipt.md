# Receipt for `a145f6bf0`, against `7ba732d34`

**No test noticed 10 of the 40 small changes listed, on 5 of the 105 changed lines counted in Swift source files:**

- `Sources/XCSiftCore/LineParser.swift:258` `let heldError = pendingXcodebuildError != nil ? 1 : 0`
  - `pendingXcodebuildError != nil` to `true`: no test fails; with nothing changed, code on this line ran
  - `pendingXcodebuildError != nil` to `false`: no test fails; with nothing changed, code on this line ran
  - `pendingXcodebuildError != nil ? 1 : 0` to `pendingXcodebuildError != nil ? 0 :  1`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/LineParser.swift:358` `guard Self.indentationWidth(of: line) > 0 || Self.isBlank(line), !candidates.contains(.re…`
  - `>` to `!=`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/LineParser.swift:367` `return .consumed(eventQueue.removeFirst())`
  - `.consumed(eventQueue.removeFirst())` to `nil`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/LineParser.swift:372` `if error.message.utf8.count < Self.maximumLineBytes, line.utf8.count <= Self.maximumLineB…`
  - `<` to `<=`: no test fails; with nothing changed, code on this line ran
  - `line.utf8.count <= Self.maximumLineBytes` to `true`: no test fails; with nothing changed, code on this line ran
  - `<=` to `<`: no test fails; with nothing changed, code on this line ran
- `Sources/XCSiftCore/LineParser.swift:378` `if !Self.isBlank(line), line.utf8.count <= Self.maximumLineBytes, let last = lookBackBuff…`
  - `line.utf8.count <= Self.maximumLineBytes` to `true`: no test fails; with nothing changed, code on this line ran
  - `<=` to `<`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.

No test arguments were given.

## Without the change

**Tests fail without the change.** With the change, 731 of 731 tests pass. Without it, of those 731 by name:

- 9 fail:
  - `-[XCSiftCoreTests.XcodebuildErrorTests testDestinationErrorKeepsTheCompatibleDestinations]`
  - `-[XCSiftCoreTests.XcodebuildErrorTests testHeldErrorAtTheEndIsAttributedToItsLines]`
  - `-[XCSiftCoreTests.XcodebuildErrorTests testHeldErrorIsAttributedToItsLines]`
  - `-[XCSiftCoreTests.XcodebuildErrorTests testIndentedDiagnosticIsReportedOnItsOwn]`
  - `-[XCSiftCoreTests.XcodebuildErrorTests testLongExplanationStopsAtTheLineLimit]`
  - and 4 more of these 9
- 0 are in no report of the tests, which shows nothing either way

Files of the change undone for this: 6 of 9. They were undone together, so this is of the change as a whole, and not of each file or line. Kept: 2 of
9 as tests, and 1 of 9 as no target's: `CLAUDE.md`. A file that is no target's is not undone, since what it is for is not known. If the code reads it,
that part of the change was not tried.

## With a small change on each changed line

105 changed lines are in Swift files of library, executable and macro targets: 46 of 105 are blank or start with `//`; 35 of 105 are other lines with
no small change listed, which says nothing about their tests; 24 of 105 have small changes listed, 40 in all. Not counted: 248 lines in test files.

| Of those 24 of 105 lines | Lines |
|---|---|
| a test caught every change listed for the line | 19 of 24 |
| no test noticed some change on the line | 5 of 24 |
| neither, and some change is not determinable | 0 of 24 |

| Of the changes listed, 40 in all | Changes |
|---|---|
| a test caught it | 30 of 40 |
| no test noticed it | 10 of 40 |
| not determinable | 0 of 40 |

3 of the 43 changes tried were on lines that did not change, and are not among the 40 of 43 counted here.
