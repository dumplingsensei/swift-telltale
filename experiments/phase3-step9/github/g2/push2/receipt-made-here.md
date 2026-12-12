# Receipt for `e42d5f9b1`, against `608e29883`

No test arguments were given.

## Without the change

**Tests fail without the change.** With the change, 156 of 156 tests pass. Without it, of those 156 by name:

- 2 fail:
  - `TelltaleCoreTests.BlameTests/blamesNoSwitchForAnErrorOnALineThatNamesOne()`
  - `TelltaleCoreTests.BlameTests/blamesNoSwitchForTheUnchangedCodeUnderTheChainsElse()`
- 0 are in no report of the tests, which shows nothing either way

Files of the change undone for this: 1 of 2. The others are tests and manifests, and were kept.

## With a small change on each changed line

9 lines were added or changed in source files:

- 7 of 9 are blank or a comment;
- for 0 of 9 no small change was listed, which says nothing about their tests;
- for 2 of 9 small changes were listed, 11 in all, to see whether a test fails.

| Of those 2 of 9 lines | Lines |
|---|---|
| a test caught every change listed for the line | 1 of 2 |
| no test noticed some change on the line | 1 of 2 |
| neither, and some change is not determinable | 0 of 2 |

| Of the changes listed, 11 in all | Changes |
|---|---|
| a test caught it | 8 of 11 |
| no test noticed it | 3 of 11 |
| not determinable | 0 of 11 |

**No test noticed some change on 1 of 2 lines:**

- `Sources/TelltaleCore/Blame.swift:54` `guard line >= 2, line <= lines.count, lines[line - 1].firstMatch(of: pattern) == nil else…`
  - `line >= 2` to `true`: no test fails; with nothing changed, code on this line ran
  - `>=` to `>`: no test fails; with nothing changed, code on this line ran
  - `<=` to `<`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.
