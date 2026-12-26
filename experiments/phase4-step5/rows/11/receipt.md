# Receipt for `0ff5dd209`, against `977c98bff`

**No test noticed 1 of the 2 small changes listed, on 1 of the 63 changed lines counted in Swift source files:**

- `Sources/FeedKit/FeedInitializable.swift:118` `guard (200 ... 299).contains(statusCode) else {`
  - `(200 ... 299).contains(statusCode)` to `!((200 ... 299).contains(statusCode))`: no test enters the block this is in

A change no test noticed is not proof of a missing test. Some changes cannot alter what the code does.

No test arguments were given.

## Without the change

**No test fails without the change.** With the change, 158 of 159 tests pass. Without it, every one of them is reported again and none failed.

Files of the change undone for this: 2 of 6. Kept: 2 of 6 as tests, and 2 of 6 as no target's: `.github/workflows/ci.yml` `README.md`. A file that is
no target's is not undone, since what it is for is not known. If the code reads it, that part of the change was not tried.

## With a small change on each changed line

63 changed lines are in Swift files of library, executable and macro targets: 29 of 63 are blank or start with `//`; 32 of 63 are other lines with no
small change listed, which says nothing about their tests; 2 of 63 have small changes listed, 2 in all. Not counted: 124 lines in test files.

| Of those 2 of 63 lines | Lines |
|---|---|
| a test caught every change listed for the line | 1 of 2 |
| no test noticed some change on the line | 1 of 2 |
| neither, and some change is not determinable | 0 of 2 |

| Of the changes listed, 2 in all | Changes |
|---|---|
| a test caught it | 1 of 2 |
| no test noticed it | 1 of 2 |
| not determinable | 0 of 2 |
