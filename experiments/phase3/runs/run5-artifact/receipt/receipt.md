# Receipt for `dc27a2e8a`, against `f2f790761`

No test arguments were given.

## Without the change

**Not shown this way.** Without the change the tests do not build, so none of them can say anything:

- `Tests/TelltaleCoreTests/TrialTests.swift:7: cannot find 'Trial' in scope`
- `Tests/TelltaleCoreTests/TrialTests.swift:8: cannot find 'Trial' in scope`
- `Tests/TelltaleCoreTests/TrialTests.swift:13: cannot find 'Trial' in scope`

Files of the change undone for this: 1 of 2. The others are tests and manifests, and were kept.

## With a small change on each changed line

13 lines were added or changed in source files:

- 5 of 13 are blank or a comment;
- for 6 of 13 no small change was listed, which says nothing about their tests;
- for 2 of 13 small changes were listed, 5 in all, to see whether a test fails.

| Of those 2 of 13 lines | Lines |
|---|---|
| a test caught every change listed for the line | 1 of 2 |
| no test noticed some change on the line | 1 of 2 |
| neither, and some change is not determinable | 0 of 2 |

| Of the changes listed, 5 in all | Changes |
|---|---|
| a test caught it | 3 of 5 |
| no test noticed it | 2 of 5 |
| not determinable | 0 of 5 |

**No test noticed some change on 1 of 2 lines:**

- `Sources/TelltaleCore/Trial.swift:11` `lines > 60`
  - `>` to `>=`: no test fails; with nothing changed, code on this line ran
  - `>` to `!=`: no test fails; with nothing changed, code on this line ran

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.
