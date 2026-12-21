# Receipt for `53598c34a`, against `724b87a03`

No test arguments were given.

## Without the change

**Not determinable.** `the change touches Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting+Tags.swift, which is`
`no test target's, and it names XCTest or Testing in an import, as test code does (2 of the 2 files`
`to undo are such). Undone, it could make other tests of those that are kept, so the two runs would` `not be known to be of the same tests`

## With a small change on each changed line

167 lines were added or changed in source files:

- 37 of 167 are blank or a comment;
- for 114 of 167 no small change was listed, which says nothing about their tests;
- for 16 of 167 small changes were listed, 21 in all, to see whether a test fails.

| Of those 16 of 167 lines | Lines |
|---|---|
| a test caught every change listed for the line | 5 of 16 |
| no test noticed some change on the line | 10 of 16 |
| neither, and some change is not determinable | 1 of 16 |

| Of the changes listed, 21 in all | Changes |
|---|---|
| a test caught it | 8 of 21 |
| no test noticed it | 12 of 21 |
| not determinable | 1 of 21 |

2 of the 23 changes tried were on lines that did not change, and are not among these 21 of 23.

**No test noticed some change on 10 of 16 lines:**

- `Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting.swift:151` `sourceLocation: sourceLocation)`
  - `expectEqualStrings( actual: errorActual + outputActual, exp…` to `removed line`: no test fails; a test enters the block this is in, and whether
    code on this line ran is not known
- `Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting.swift:155` `process.terminationStatus == exitCode.rawValue,`
  - `process.terminationStatus == exitCode.rawValue` to `true`: no test fails; a test enters the block this is in, and whether code on this line ran
    is not known
- `Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting.swift:182` `ProcessInfo.processInfo.environment["RECORD_SNAPSHOTS"] != nil`
  - `ProcessInfo.processInfo.environment["RECORD_SNAPSHOTS"] != …` to `false`: no test fails; a test enters the block this is in, and whether code on
    this line ran is not known
- `Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting.swift:184` `if record || recordEnvironment || !snapshotExists {`
  - `||` to `&&`: no test fails; a test enters the block this is in, and whether code on this line ran is not known
  - `||` to `&&`: no test fails; a test enters the block this is in, and whether code on this line ran is not known
- `Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting.swift:188` `withIntermediateDirectories: true,`
  - `true` to `false`: no test enters the block this is in
- `Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting.swift:189` `attributes: nil)`
  - `try FileManager.default.createDirectory( at: snapshotDirect…` to `removed line`: no test enters the block this is in
- `Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting.swift:191` `to: snapshotFileURL, atomically: true, encoding: .utf8)`
  - `true` to `false`: no test enters the block this is in
  - `try recordedValue.write( to: snapshotFileURL, atomically: t…` to `removed line`: no test enters the block this is in
- `Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting.swift:192` `Issue.record("Recorded new baseline", sourceLocation: sourceLocation)`
  - `Issue.record("Recorded new baseline", sourceLocation: sourc…` to `removed line`: no test enters the block this is in
- `Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting.swift:199` `sourceLocation: sourceLocation)`
  - `expectEqualStrings( actual: actual, expected: expected, sou…` to `removed line`: no test fails; a test enters the block this is in, and whether
    code on this line ran is not known
- `Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting.swift:200` `return expected`
  - `expected` to `nil`: no test fails; a test enters the block this is in, and whether code on this line ran is not known

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.

**Not determinable on 1 of 16 lines:**

- `Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting+Tags.swift:30` `return .enabled(if: true)`
  - `true` to `false`: not determinable: `the tests are reported as passing, but its log does not hold every test of the baseline, each with`
    `the outcome it had (563 tests named, the baseline has 563)`
