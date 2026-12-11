# Receipt for `eabd1e2f4`, against `ef1ac3094`

No test arguments were given.

## Without the change

**Not shown this way.** Without the change the tests do not build, so none of them can say anything:

- `Tests/ArgumentParserUnitTests/ParsableArgumentsValidationTests.swift:608: cannot find 'UniqueSubcommandNamesValidator' in scope`
- `Tests/ArgumentParserUnitTests/ParsableArgumentsValidationTests.swift:611: cannot find 'UniqueSubcommandNamesValidator' in scope`
- `Tests/ArgumentParserUnitTests/ParsableArgumentsValidationTests.swift:620: cannot find 'UniqueSubcommandNamesValidator' in scope`

Files of the change undone for this: 3 of 4. The others are tests and manifests, and were kept.

## With a small change on each changed line

56 lines were added or changed in source files:

- 20 of 56 are blank or a comment;
- for 30 of 56 no small change was listed, which says nothing about their tests;
- for 6 of 56 small changes were listed, 11 in all, to see whether a test fails.

| Of those 6 of 56 lines | Lines |
|---|---|
| a test caught every change listed for the line | 5 of 6 |
| no test noticed some change on the line | 1 of 6 |
| neither, and some change is not determinable | 0 of 6 |

| Of the changes listed, 11 in all | Changes |
|---|---|
| a test caught it | 10 of 11 |
| no test noticed it | 1 of 11 |
| not determinable | 0 of 11 |

**No test noticed some change on 1 of 6 lines:**

- `Sources/ArgumentParser/Validators/UniqueSubcommandNamesValidator.swift:49` `countedNames[name].flatMap { $0 > 1 ? (name, $0) : nil }`
  - `>` to `!=`: no test fails; a test enters the block this is in, and whether code on this line ran is not known

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.
