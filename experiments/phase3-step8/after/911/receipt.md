# Receipt for `6a2c3e126`, against `a9f19b52f`

No test arguments were given.

## Without the change

**Tests fail without the change.** With the change, 564 of 564 tests pass. Without it, of those 564 by name:

- 3 fail:
  - `-[ArgumentParserExampleTests.MathExampleTests testMathFishCompletionScript]`
  - `-[ArgumentParserUnitTests.CompletionScriptTests testBase_Fish]`
  - `-[ArgumentParserUnitTests.DefaultAsFlagCompletionTests testDefaultAsFlagCompletion_Fish]`
- 0 are in no report of the tests, which shows nothing either way

Files of the change undone for this: 1 of 4. The others are tests and manifests, and were kept.

## With a small change on each changed line

50 lines were added or changed in source files:

- 0 of 50 are blank or a comment;
- for 41 of 50 no small change was listed, which says nothing about their tests;
- for 9 of 50 small changes were listed, 20 in all, to see whether a test fails.

| Of those 9 of 50 lines | Lines |
|---|---|
| a test caught every change listed for the line | 8 of 9 |
| no test noticed some change on the line | 1 of 9 |
| neither, and some change is not determinable | 0 of 9 |

| Of the changes listed, 20 in all | Changes |
|---|---|
| a test caught it | 19 of 20 |
| no test noticed it | 1 of 20 |
| not determinable | 0 of 20 |

8 of the 28 changes tried were on lines that did not change, and are not among these 20 of 28.

**No test noticed some change on 1 of 9 lines:**

- `Sources/ArgumentParser/Completions/FishCompletionsGenerator.swift:133` `guard positionalComparison == "-eq" else {`
  - `positionalComparison == "-eq"` to `true`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.
