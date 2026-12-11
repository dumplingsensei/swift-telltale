# Receipt for `f4b57dcef`, against `a1cc40d99`

No test arguments were given.

## Without the change

**Not determinable.** `the change touches Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting.swift, which is no`
`test target's, and it names XCTest or Testing in an import, as test code does (1 of the 1 files to`
`undo are such). Undone, it could make other tests of those that are kept, so the two runs would not` `be known to be of the same tests`

## With a small change on each changed line

32 lines were added or changed in source files:

- 7 of 32 are blank or a comment;
- for 21 of 32 no small change was listed, which says nothing about their tests;
- for 4 of 32 small changes were listed, 4 in all, to see whether a test fails.

| Of those 4 of 32 lines | Lines |
|---|---|
| a test caught every change listed for the line | 2 of 4 |
| no test noticed some change on the line | 2 of 4 |
| neither, and some change is not determinable | 0 of 4 |

| Of the changes listed, 4 in all | Changes |
|---|---|
| a test caught it | 2 of 4 |
| no test noticed it | 2 of 4 |
| not determinable | 0 of 4 |

**No test noticed some change on 2 of 4 lines:**

- `Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting.swift:27` `public private(set) var fulfilled = false`
  - `false` to `true`: no test fails; a test enters the block this is in, and whether code on this line ran is not known
- `Sources/ArgumentParserTestHelpers/TestHelpers+SwiftTesting.swift:54` `didRunExpectation.fulfill()`
  - `didRunExpectation.fulfill()` to `removed line`: no test enters the block this is in

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.
